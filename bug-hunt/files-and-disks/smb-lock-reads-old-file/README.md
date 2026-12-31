# Two machines, one Samba share, one file lock: the second machine reads the old file

**Status:** reproduced on Linux f69035c81d7 (Dec 29, 2026) as the client, with Samba 4.19.5 and with the kernel's own server (ksmbd).
The same code is in 2.6.12 (2005) and in Ubuntu's 6.8, and Ubuntu's 6.8 shows it when the server is slow.

**Harm:** machine A locks a file, changes it, unlocks. Machine B locks the file and reads the **old** content, or a mix of old and new.
B then adds its own change and writes it back. A's change is gone. No program gets an error.

**Class:** two owners (1 of 5). For a moment the lock belongs to B, and the newest content still belongs to A.

**Setup:** nothing special. Two Linux machines, `mount -t cifs` with default options, a file used by both, `fcntl` locks as in the manual.

**Earlier reports:** none found. Checked: three web searches, five pages (two client patches from 2026, one Red Hat bug, one Samba bug, Microsoft's text).
lore.kernel.org refused access. Not sent.

## The two beliefs

The server gives the only user of a file a permit to **keep writes in its own memory**. When a second machine opens the file, the server asks
the first one to give the permit back, and waits for the answer. This is called a break.

| | believes |
|---|---|
| the server | "A answered. So everything A wrote is here, I can let B in" |
| A's kernel, `cifs_oplock_break()` | "I only lose the permit to keep **writes**, I may still keep the file for **reading**. So starting the write is enough, I don't have to wait" |

The code (`fs/smb/client/file.c`):

    rc = filemap_fdatawrite(inode->i_mapping);          start sending
    if (!cache_read || purge_cache) {
            rc = filemap_fdatawait(inode->i_mapping);   wait, but only when the reading permit is lost, too
            ...
    }
    ... then the answer goes to the server

And `unlock` sends nothing while A has the permit, neither the data nor the unlock. NFS does it: "Flush all pending writes before doing anything with locks".

Microsoft's text for clients (MS-SMB2 3.2.5.19.2): when the permit for writes is lost, "the client MUST flush any cached data associated with this file by
issuing one or more SMB2 WRITE requests". It does not say in words that the answer has to wait for them.

## Every value, step by step

One number in the file, old = 1. Both programs do: lock, read, add 1, write, unlock.

| Step | A's memory | on the way | server | B |
|---|---|---|---|---|
| 1 A locks, reads 1, writes 2 | **2** | | 1 | |
| 2 A unlocks. Nothing is sent, the permit covers it | **2** | | 1 | |
| 3 B opens. The server asks A for the permit | 2 | | 1 | waits |
| 4 A starts the write | 2 | **2** | 1 | waits |
| 5 A answers "you have it back" | 2 | **2** | 1 | waits |
| 6 the server lets B in. B locks | 2 | **2** | 1 | has the lock |
| 7 B reads | 2 | 2 | **1** | **reads 1** |
| 8 A's write arrives | 2 | | 2 | 1 |
| 9 B writes 1 + 1 | | | **2, should be 3** | 2 |

**The hard step is 5.** Both messages leave in the right order, first the data, then the answer. But the server works on them side by side:
a write goes to a helper thread, the answer is handled at once.

A traced run shows it (`s1` = A, `s2` = B):

    s1 unlock kept local
    s1 BREAK to: reading yes, writing no
    s1 break: write started, now push locks
    s2 opened, sends its lock, gets it
    s2 reads 8 bytes                              1, the old number
    s1 WRITE reached the server: 8 bytes          2, too late

## Result

`hand_over.py`: A writes a new version, unlocks, and only **then** tells B. So B's turn really comes later.

| Share, client | B reads right | old version | mixed |
|---|---|---|---|
| Samba, 1 MB | 138 of 150 | **7** | **5** |
| Samba, 64 KB | 144 of 150 | **5** | **1** |
| Samba, 1 MB, B comes **2 seconds** later | 36 of 40 | **2** | **2** |
| ksmbd, 16 MB | 24 of 25 | 0 | **1** |
| Samba, 1 MB, A calls `fsync` before the unlock | 40 of 40 | 0 | 0 |
| Samba, 1 MB, A closes the file before it tells B | 150 of 150 | 0 | 0 |
| NFS, 1 MB | 190 of 190 | 0 | 0 |
| **Samba, 1 MB, trial fix** | 150 of 150 | 0 | 0 |

The pause does not help: A's data stays in A's memory until somebody else opens the file, or for about 30 seconds.

`take_turns.py`: two programs take turns, each adds 1.

| Share, client | turns | two programs read the same number |
|---|---|---|
| Samba | 6,135 in 9 runs | **15** |
| ksmbd | 1,460 in 3 runs | **1** |
| Samba, `fsync` before the unlock | 2,732 in 2 runs | 0 |
| NFS | 4,065 | 0 |
| **Samba, trial fix** | 7,367 in 9 runs | 0 |

## Who meets it

Two or more Linux machines that change the **same file** on a file server and take turns with file locks: small databases, counters, mail folders, job lists.

    needs all of these:
      Linux client over SMB (default options)
      the program keeps the file open after the unlock, or the other machine comes before the close
      the program does not call fsync before the unlock
    then, on my test machine: 12 of 150 = 1 in 12 hand-overs wrong at 1 MB, about 1 in 400 turns
    for a tiny file in a busy loop, and nearly every one when the server is slow (next section)

- **Safe:** programs that `fsync` before the unlock. SQLite does that with its normal settings.
- **Safe:** programs that close the file before they give up the lock (a separate lock file), and one machine alone.
- **A second, smaller hole in the same place.** Some runs of `take_turns.py` ended early, with and without the fix: a program that held the lock got
  "Permission denied" or "Input/output error". A traced run shows why. A closes and opens the file again while its answer to an older break is still
  on the way. The new open gets a new permit, A keeps its next lock to itself, and the server is asked to break again. Then the **old** answer arrives,
  the server takes it for the new one and lets B in. A sends its lock too late and is refused. Both have the lock. About 1 in 2,500 turns, and here one
  program does get an error. I did not test a fix for it.
- I don't know how many programs are in the unsafe group. How often it goes wrong depends on the server: the slower a write, the more often.

## Ubuntu 6.8, and why the server's speed decides

Two virtual machines with Ubuntu 6.8.0-163 on one Samba share, `two_machines.c`, 1 MB:

| Server | right | old version |
|---|---|---|
| fast, idle | 40 of 40 (and 160 of 160 in two other runs) | 0 |
| every write takes 20 ms (`slow_server.c`, my own delay) | **1 of 40** | **39** |
| the same, `fsync` before the unlock | 40 of 40 | 0 |

So Ubuntu's client doesn't wait either. On a fast server the data wins the race. When the server needs longer for a write than for letting B in,
B nearly always reads the old file. The 20 ms are made up by me. I did not measure a real slow disk.

## Model

`model/SmbLock.tla`: one change, one unlock, one open from the other machine, data and answer travel on their own.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 12 | B reads the old version, 8 steps |
| `fixed.cfg` | 10 | holds |
| `savefirst.cfg` (the program calls `fsync`) | 9 | holds |

## Trial fix

`fix-sketch.diff`: when the permit for writes is lost, wait until the data has arrived, then answer. The file stays in memory for reading as before.
A sketch, not a patch. The answer comes later by the time of the write, and a server waits for it only for a limited time.

## Run it

Needs root, `samba`, `cifs-utils`, python3 and the kernel under test. Everything runs on one machine, two network name spaces play the two machines.

    sudo python3 hand_over.py samba 1048576 150
    sudo python3 hand_over.py samba 1048576 150 fsync
    sudo python3 take_turns.py samba 25 1
    gcc -shared -fPIC -o slow.so slow_server.c -ldl       # then start smbd with LD_PRELOAD=./slow.so

`trace-lines.diff` adds the lines of the traced run. `two_machines.c` is the same test for two real machines.

## Your turn (no answers here)

1. In the steps table, let B be the one with the permit at step 9. Who loses what now?
2. Why does the same code do the right thing when A loses **both** permits? Which event decides that A loses both?
3. `unlock` could send the data itself, as NFS does. Which rows of the result table would change, and what would it cost a program that locks 1000 times a second alone?
