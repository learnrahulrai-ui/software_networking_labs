# Folder shared with a virtual machine (9p): one line from the guest wipes out what the host just wrote

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026) and in QEMU guests with **Ubuntu's own kernels 6.8.0-163, 6.17.0-42 and 7.0.0-56**.
**Linux 6.3, the last one before the change: right 33 of 33 times with the same mount option.**
A trial fix gives 0 wrong.

**Harm:** you share a folder of your computer (the host) with a virtual machine (the guest) over 9p, mounted with `cache=mmap`. A program in the guest
has a file open, `tail -f` is enough. You change the file on the host. Then something in the guest writes to the same file.

| What happens on the host | then in the guest | The file on the host afterwards |
|---|---|---|
| a program adds 5 lines to a log | `echo hello >> log` | **the guest's line lies on top of the host's first new lines** |
| you change setting 5 of a file | a program changes setting 20 | **setting 5 has its old text again** |

And without any write in the guest:

| What happens on the host | In the guest |
|---|---|
| a program adds lines to a log | `tail -f` (one that looks by itself) prints **zero bytes instead of the lines** |
| you change the file | a second program that opens it now reads **the old text** |

No error on either side.

**Class:** two owners (3 of 5). The file's size comes from the host, its text from the guest's memory. Nobody compares the two.

**Setup:** guest kernel 6.4 or newer (tested from 6.8 on, 6.4 to 6.7 by reading), 9p, `cache=mmap` (reading alone: also `cache=readahead`), a guest program that keeps the file open.
`cache=none`, the kernel's default, is right.

**Earlier reports:** none found for lost text of the host. 9 searches, 11 pages. What is known:
the 9p developers said in February 2026 about a repair for something else that with a cache "the client can be considered correct", and that they don't like
"that we'd never catch a server update that happens much later". So they know that the guest can miss changes. A sketch that would notice them was posted there in
December 2025, it is not in this tree. Two other 9p faults of 2025 and 2026 (files that the guest itself writes) look alike and are not this one.
lore.kernel.org refused access, some GitHub pages were rate limited, WSL's issue list I could only search, not read. Not sent.

## The two beliefs

| Who | believes |
|---|---|
| the 9p client, since commits d9bc0d11e33b and 1543b4c5071c (March 2023, Linux 6.4) | "`cache=mmap` may keep the text of files in memory. When the file is closed everywhere, I forget it" |
| people and tools that chose `cache=mmap` before | "`mmap`: minimal cache that is only used for read-write mmap. Nothing else is cached, like `cache=none`". That is the kernel's own manual until Linux 6.3 |

The second belief is still alive:

- **Lima** (Linux machines on a Mac or on Linux): its manual says 9p is the default with QEMU since 1.0, and `mmap` the default for folders that the guest may write to.
- A project that runs a Linux desktop on a Mac writes in its script that `cache=mmap` "keeps reads and directory listings coherent with changes made on the Mac".
- Another one pinned it "so the guest sees what your computer writes" (title only, I could not open the page).

Inside the kernel the same split:

| Code | believes |
|---|---|
| `v9fs_stat2inode_dotl()`: `stat` brings a new size | "The host knows the size, I take it" |
| the page cache | "The page I have is complete. Behind the old end it has zeros" |
| `v9fs_file_open()` | "The file is in memory already, somebody has it open. I don't ask the host" |
| netfs, writing | "The whole page is good. I send it back" |

The manual of today warns only about `loose` and `fscache`: "changes on the server are not guaranteed to be reflected". For `mmap` it promises nothing and warns of nothing.

## Every value, step by step

A log with 10 lines, 190 bytes. All of it is in one page of 4096 bytes.

| Step | What happens | size on the host | size the guest believes | bytes 190 to 290 in the guest's page |
|---|---|---|---|---|
| 1 | guest: `tail -f log` reads it, keeps it open | 190 | 190 | zeros |
| 2 | host: 5 lines more, 100 bytes | **290** | 190 | zeros |
| 3 | guest: `tail` asks for the size | 290 | **290** | **zeros** |
| 4 | guest: `tail` reads bytes 190 to 290 from its page | | | prints 100 zero bytes |

The other way to go after step 2:

| Step | What happens | size on the host | size the guest believes | bytes 190 to 212 on the host |
|---|---|---|---|---|
| 3 | guest: `echo "one line of the guest" >> log`. The file is in memory, so no question to the host | 290 | **190** | `line 10 of the host` |
| 4 | "the end" is 190. 22 bytes go there | 290 | 212 | **`one line of the guest`** |

    190 + 22 = 212, and the host's lines began at 190
    "line 10 of the host" is gone, of "line 11" the first two letters

The file on the host after it (Ubuntu 7.0):

    line 9 of the host
    one line of the guest
    ne 11 of the host
    line 12 of the host

**The hard step is 3.** Opening a file normally asks the server. Here the guest skips it, because another program holds the file, so it counts as known.

## Result

QEMU, one folder of the host, every kernel once per case, `guest.sh`:

| Guest kernel | host's lines after a line of the guest | host's edit after an edit of the guest | the same, nobody holds the file open | `cache=none` |
|---|---|---|---|---|
| Ubuntu 6.8.0-163 | **overwritten** | **gone** | right, right | right |
| Ubuntu 6.17.0-42 | **overwritten** | **gone** | right, right | right |
| Ubuntu 7.0.0-56 | **overwritten** | **gone** | right, right | right |

Newest kernel and Linux 6.3, `share.py`, 3 rounds each:

| Case | `cache=mmap` | `cache=readahead` | `cache=none` | `mmap` with the trial fix | **`mmap` on Linux 6.3** |
|---|---|---|---|---|---|
| `tail -f` while the host adds 10 lines | **3 of 3 print zeros** | **3 of 3 print zeros** | 0 | 0 of 3 | 0 |
| the host's lines, then a line of the guest | **3 of 3 overwritten** | 0 | 0 | 0 of 3 | 0 |
| the host's edit, then an edit of the guest | **3 of 3 gone** | 0 | 0 | 0 of 3 | 0 |
| a second guest program reads the host's edit | **3 of 3 old text** | **3 of 3 old text** | 0 | 0 of 3 | 0 |
| all of them, nobody holds the file open | 0 | 0 | 0 | 0 | 0 |

## Against this find

- A guest program must hold the file open at that moment. When nobody does, the guest forgets the file on close, and everything is right.
- Many editors write a new file and rename it (vim often does, `git` always). Then the guest sees the new one. Programs that write into the file itself are hit: logs, `>>`, `sed` without `-i`, many settings files.
- `cache=mmap` must be chosen. QEMU users who mount by hand get `none`.
- Lima on a Mac with Apple's own virtualization uses virtiofs, not 9p.
- The developers may answer: with a cache the client is the master. Then the manual should say so, as it does for `loose`.
- `tail -f` of Debian and Ubuntu waits for a signal that 9p never sends, so it prints nothing at all. The zeros come with `tail ---disable-inotify`, busybox `tail` and programs that look again and again.
- **WSL2** shares the Windows disks over 9p, too, with a kernel after 6.4. Whether it is hit depends on Microsoft's server and mount options. **I could not test it and claim nothing.** `mount | grep 9p` shows the options.

## Who meets it

    needs all of these:
      a folder shared over 9p with cache=mmap            Lima with QEMU: the default for writable folders
      a file that a guest program keeps open             tail -f, less, a server with its log or data file
      the host writes into that same file
    then: a second reader in the guest is wrong every time
    and with one more write from the guest: text of the host is lost, every time

I don't know how many people run such a setup, and found no number. Two sides writing one file is less common than reading it.

**Until it is fixed:** `cache=none`, or virtiofs.

## Model

`model/SharedFile.tla`: one file with two places, a host that edits and adds, a guest that looks, reads and writes.

| Config | States | Result |
|---|---|---|
| `asis-edit.cfg` | 6 | the host's edit is gone, 3 states |
| `asis-line.cfg` | 8 | the host's line is gone, 3 states |
| `asis-zeros.cfg` | 14 | the guest reads zeros, 4 states |
| `fixed.cfg` | 18 | all three hold |

## Trial fix

`fix-sketch.diff`: open asks the host once, as NFS does. When size or date differ from what the guest knows, it sends its own changes, forgets the pages
and forgets from where on "the server has only zeros". The last part is needed: without it the newest kernel still answers with zeros after the pages are gone.
A sketch, not a patch. It costs one question per open, and the guest forgets a file after its own writes more often than needed.

## Run it

By hand, `~/share` on the host is `/mnt` in the guest:

    host:             seq 1 10 > ~/share/a.log; chmod 666 ~/share/a.log
    guest, window 1:  exec 3< /mnt/a.log; cat <&3
    host:             seq 11 15 >> ~/share/a.log
    guest, window 2:  echo guest >> /mnt/a.log
    host:             cat ~/share/a.log

By script, one machine with a throwaway disk image, root, package `diod` as the server. `ignoreqv` because this server gives no version numbers, which would switch the cache off:

    sudo env NINEOPT=,ignoreqv MORE=1 python3 share.py 3 mmap none
    sudo env NINEOPT=,ignoreqv python3 share.py 3 mmap none

In a QEMU guest with `-virtfs` twice for the same folder (tags `one` and `two`): `sh guest.sh`

## Your turn (no answers here)

1. The log has 4090 bytes, and the host adds 100. Write the table for a guest that reads on. Which bytes are zeros and which are right?
2. The guest program closes the file between step 2 and step 3 of the second table. Which column changes?
3. Two guest programs hold the file open, the host changes setting 5, and the guest writes nothing. For how long does the guest show the old text?
