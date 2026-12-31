# Two machines, one SMB share: my small write turns the other machine's text into zeros

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026) and with two separate machines running **Ubuntu's 7.0.0-56**, one of
the kernels that Ubuntu 24.04 offers as an update, and 6.11.0-29, 6.14.0-37 and 6.17.0-42. Ubuntu's 6.8.0-163: right every time.
A trial fix of one `if` gives 0 wrong.

**Harm:** machine B adds 9000 bytes to a file and closes it. Then machine A changes 100 other bytes. Up to 4 KB of what **B** wrote are now zeros,
on the server, for everybody. Nobody gets an error. The programs never write at the same moment, and a file lock does not help.

**Class:** stale decision. That class has its 5 already. This one takes the place of `../btrfs-frozen-replace/`, the weakest of them.

**Setup:** nothing special. Two Linux machines, `mount -t cifs` with default options, Samba 4.19.5 or the kernel's own server (ksmbd).

**Earlier reports:** none found. Checked: three web searches, one patch series from April 2026 that repairs four other places
around the same number (I read 100,000 of its 120,000 characters). lore.kernel.org refused access. Not sent.

## The two beliefs

The client keeps two numbers for every file:

| Number | Means | Who uses it |
|---|---|---|
| size | how long the file is | reads, "seek to the end" |
| zero point | "above here the server has nothing" | a small write: above it, don't fetch the old 4 KB from the server, fill the rest with zeros |

Another machine made the file longer. The next time A opens the file, the server tells the new length:

| Code | believes |
|---|---|
| `cifs_fattr_to_inode()` (`fs/smb/client/inode.c`) | "I store the new length. That is all there is to do" |
| `netfs_perform_write()` (`fs/netfs/buffered_write.c`) | "the zero point is right. Whoever changes the length moves it, too" |

The comment there: "If the page is above the zero-point then we assume that the server would just return a block of zeros".
AFS, the first file system to use this code, does move the zero point when the server's length jumps (`afs_apply_status()`).
The SMB client moves it for its own writes, and when it throws its memory of the file away. That happens before a **read** and not before a **write**.

## Every value, step by step

A block is 4096 bytes. 5000 bytes = block 0 and a part of block 1.

| Step | A's size | A's zero point | block 3 on the server (byte 12288 to 14000) |
|---|---|---|---|
| 1 A writes 5000 bytes, closes | 5000 | 5000 | nothing |
| 2 B adds 9000 bytes, closes | 5000 | 5000 | 1712 bytes of B |
| 3 A opens. The server says: 14000 long | **14000** | **5000** | 1712 bytes of B |
| 4 A writes 100 bytes at 13500 | 14000 | 5000 | 1712 bytes of B |
| 5 A's kernel: block 3 starts at 12288, 12288 >= 5000, "the server has nothing here" | | | |
| 6 so it makes a block of zeros, puts the 100 bytes in | | | 1712 bytes of B |
| 7 A closes. The whole block goes to the server | 14000 | | **1212 zeros, 100 of A, 400 zeros** |

    lost: 1712 - 100 = 1612 bytes of B

**The hard step is 3.** Two numbers about one thing, and only one of them is told the news.

If A **reads** the file between 3 and 4, everything is right: a read throws the old notes away.

## Result

`records.py`, two machines take turns, the next one starts only after the other has closed the file:

| What the programs do | pause | newest, Samba | newest, ksmbd | newest, NFS | trial fix |
|---|---|---|---|---|---|
| A writes 5000, B adds 9000, A changes 100 bytes | 0.01 to 0.7 s, six pauses | **wrong 60 of 60** | **60 of 60** | 0 of 60 | 0 of 24 |
| the same | none | 5 of 25 | **25 of 25** | 0 of 10 | 0 of 4 |
| the same | 1.1 s | 0 of 25 | 0 of 15 | 0 of 10 | 0 of 4 |
| open, seek to the end, add 900 bytes, close. 12 times, in turn | 0.05 s | **4 of 4** files | **4 of 4** | | 0 of 4 |
| the same **with a file lock** around it | 0 and 0.05 s | **8 of 8** | **4 of 4** | | 0 of 8 |
| append mode (`>>`) | 0.05 and 0.5 s | 0 of 8 | | | |

In the 12 record files 808 or 1212 of 10,800 bytes are zeros: one hole each time B's record crosses into a new block.

`two_machines.py`, two virtual machines with the same Ubuntu kernel, Samba on the host:

| | 6.8.0-163 | 6.11.0-29 | 6.14.0-37 | 6.17.0-42 | 7.0.0-56 |
|---|---|---|---|---|---|
| A writes 5000, B adds 9000, A changes 100, pause 0, 0.1 and 0.5 s | right, 15 of 15 | **wrong, 15 of 15** | **wrong, 15 of 15** | **wrong, 15 of 15** | **wrong, 15 of 15** |
| the same, 1.5 s | right, 5 of 5 | right, 5 of 5 | right, 5 of 5 | right, 5 of 5 | right, 5 of 5 |
| 12 records in turn, pause 0 and 0.1 s | right, 6 of 6 | **wrong, 6 of 6**, 8412 of 10,800 bytes are zeros | the same, 6 of 6 | the same, 6 of 6 | **wrong, 6 of 6**, 1212 zeros |

So it came between 6.8 and 6.11. In 6.10 the SMB client began to use the shared code with the zero point.

## Against this find

- The manual (`mount.cifs`, `actimeo`) says that A asks the server for a file's attributes only once a second, and "during this period the changes
  that occur on the server remain undetected". That is why it stops after a second. But not seeing B's text is one thing, wiping it out is another.
- The same manual on the default mode, `cache=strict`: "the cache is only trusted when the client holds an oplock", and "when multiple clients are
  accessing the same set of files, then cache=strict is recommended".
- It needs both machines to use the same file within about a second, and the write must not be in append mode.

## Who meets it

    needs all of these:
      two Linux machines, same file on an SMB share, a kernel newer than 6.8
      A used the file less than about a second ago
      B made it longer, over the edge of a 4 KB block
      A writes a part of a block above the old end, without reading first
    then: every time

Programs that do this: files with records of a fixed size, small databases, anything that locks, seeks to the end and writes. Two machines
that work on the same queue or journal do that all day. People with one machine, or with one writer per file, never meet it.

**Until it is fixed:** mount with `actimeo=0` (0 wrong of 12 files) or `cache=none` (0 wrong of 84), or open the file in append mode.

## Model

`model/ZeroPoint.tla`: four blocks, two machines, one turn each.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 5 | B's block is zeros, 4 steps |
| `fixed.cfg` | 5 | holds |

## Trial fix

`fix-sketch.diff`: when the server says that the file is longer than the zero point, move the zero point to the new length. One `if`, as AFS does it.
A sketch, not a patch: I did not check every place that uses the number.

## Run it

Needs root, `samba`, `cifs-utils`, python3. Everything runs on one machine, two network name spaces play the two machines.

    sudo python3 records.py samba 10
    sudo python3 records.py samba 4 - records op=lockend
    sudo python3 records.py samba 4 actimeo=0 records op=lockend

By hand, on machine A, with the share in `/share` on both machines and `ssh B` working. The three lines must run within a second:

    python3 -c "open('/share/f','wb').write(b'a'*5000)"
    ssh B "python3 -c \"f=open('/share/f','r+b'); f.seek(0,2); f.write(b'b'*9000)\""
    python3 -c "f=open('/share/f','r+b'); f.seek(0,2); f.write(b'c'*100)"
    sleep 2; tr -d abc < /share/f | wc -c          0 is right

## Your turn (no answers here)

1. Let B add 3000 bytes instead of 9000. Is anything lost? Which line of the steps table decides it?
2. A's own first write moves the zero point, B's does not. Which third event moves it, and why does it come too late for a write?
3. Six records of 700 bytes, in turn. Work out which record gets the hole, before you run it.
