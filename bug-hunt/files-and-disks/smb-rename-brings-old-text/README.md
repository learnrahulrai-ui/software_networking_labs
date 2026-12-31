# An SMB share: you edit a file and rename it, the other machine opens the new name and gets the old text

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026) and with two separate machines running **Ubuntu's own kernels** 6.8.0-163
(the standard kernel of 24.04), 6.17.0-42 and 7.0.0-56. A trial fix gives 0 wrong.

**Harm:** three ordinary jobs, nobody gets an error.

| Machine B | Machine A, who had read the file before | A gets |
|---|---|---|
| edits `report.txt`, renames it to `report-final.txt` | `cat report-final.txt` | **the old text** |
| writes 600 more lines to `app.log`, it is rotated to `app.log.1` | `grep ERROR app.log.1` | **zero bytes instead of the 600 lines** |
| edits and renames | `sed -i ... report-final.txt` | the old text, and **writes it back: B's edit is gone from the server** |

It does not wear off by itself: ten minutes later it was the same.

**Class:** no owner. That class has its 5 already. This one takes the place of `../btrfs-ignores-dirsync/`, the weakest of them.

**Setup:** nothing special. Two Linux machines, `mount -t cifs` with default options, Samba 4.19.5 or the kernel's own server (ksmbd).

**Earlier reports:** the cause is known for one case. Red Hat bug 1933527 (2021): old data after a file was deleted and its number used again,
on the old SMB 1 protocol. The repair (commit cee8f4f6fca) put the missing call into the SMB 1 open **only**, and says
"This only happens for SMB1 (deprecated) and when posix are used". Here it happens with SMB 3.1.1, today's default.
For that I found no report. Checked: 5 web searches, 6 pages, among them three patch series of June to August 2026. lore.kernel.org refused access. Not sent.

## The two beliefs

A keeps the pages of a file after it closes it. When A meets the file again, the server tells its date and size:

| Code | believes |
|---|---|
| `cifs_revalidate_cache()` (`fs/smb/client/inode.c`), called by every question to the server | "the date is new, so A's pages are old. I set a mark. Whoever opens the file throws the pages away" |
| `cifs_open()` and the read after it (`fs/smb/client/file.c`) | "whoever looked up the name has already thrown old pages away. I got the server's promise that nobody else writes, so I read from the pages" |

Who throws them away? `cifs_revalidate_mapping()`. Its callers on the way to a read:

| Way in | throws old pages away |
|---|---|
| a name A **knows**: `cifs_d_revalidate()` | yes |
| a name A **does not know**: `cifs_lookup()` | **no** |
| `cifs_open()`, SMB 1 with posix | yes, since 2021 |
| `cifs_open()`, SMB 2 and 3 | **no** |
| `cifs_atomic_open()` (open or create) | **no** |

The server gives each file a number that stays when the name changes. So behind the new name A finds its old notes, with the old pages.

## Every value, step by step

old text = 5290 bytes, new text = 5304 bytes.

| Step | text on the server | A's pages | A's length | mark "pages are old" |
|---|---|---|---|---|
| 1 A reads `report.txt`, closes | old | old | 5290 | no |
| 2 B writes the new text | new | old | 5290 | no |
| 3 B renames it to `report-final.txt` | new | old | 5290 | no |
| 4 A looks up `report-final.txt`: same number, new date | new | old | **5304** | **yes** |
| 5 A opens. The server promises: nobody else writes now | new | old | 5304 | yes, nobody looks |
| 6 A reads | new | old | 5304 | yes |

    A reads 5304 bytes: 5290 of the old text + 14 zero bytes. A text that never existed
    A opens it a second time: now the name is known, the pages go, the new text comes

**The hard step is 4.** The right thing is noticed there, and written down where nobody on this path reads it.

The log file: 5290 bytes read before, 12,600 added. The last page is kept, and above the old end A believes "the server has nothing here"
(the zero point of `../smb-zeros-over-other-machine/`). So all 12,600 bytes are zeros. On 6.8, which has no zero point: 2902, the rest of the last page.

## Result

`new_name.py`, 2 seconds between the steps, newest kernel, SMB 3.1.1:

| What B does, what A runs | Samba | ksmbd | NFS | trial fix, Samba and ksmbd |
|---|---|---|---|---|
| edit, rename, `cat` the new name | **old text, 10 of 10** | **10 of 10** | 0 of 10 | 0 of 10 and 0 of 10 |
| edit, move to another folder, `cat` | **10 of 10** | **10 of 10** | 0 of 10 | 0 of 10 and 0 of 10 |
| edit, rename, `sed -i`: B's edit gone from the server | **10 of 10** | **10 of 10** | 0 of 10 | 0 of 10 and 0 of 10 |
| 600 lines added, log rotated: read as zero bytes | **10 of 10**, all 12,600 bytes | **10 of 10** | 0 of 10 | 0 of 10 and 0 of 10 |
| control: edit, no rename | 0 of 10 | 0 of 10 | 0 of 10 | 0 of 10 and 0 of 10 |
| control: `ls -l` in the folder first, then `cat` | 0 of 10 | 0 of 10 | 0 of 10 | 0 of 10 and 0 of 10 |

Ten minutes between the rename and the `cat`, Samba: old text, 1 of 1.

`two_machines.py`, two virtual machines with the same Ubuntu kernel, Samba on the host:

| | 6.8.0-163 | 6.17.0-42 | 7.0.0-56 |
|---|---|---|---|
| edit, rename, `cat` after 2 s and after 30 s | **old, 5 of 5** | **5 of 5** | **5 of 5** |
| edit, move to another folder, `cat` | **old, 3 of 3** | **3 of 3** | **3 of 3** |
| edit, rename, `sed -i` | **edit gone, 3 of 3** | **3 of 3** | **3 of 3** |
| log rotated, zero bytes in place of new lines | **2902, 3 of 3** | **12,600, 3 of 3** | **12,600, 3 of 3** |
| control: edit, no rename | right, 3 of 3 | right, 3 of 3 | right, 3 of 3 |

## Against this find

- Only the **first** open of the new name is wrong. The second one is right.
- Only when A opens the name without asking for it before. `cp`, `tar` and `ls -l` first ask "does it exist, how long is it", and that heals it.
  Tried: `cat`, `grep`, `sed -i` and a Python `open()` are wrong, `cp` and `tar` are right.
- A must still have the old pages, so it must have read the file before, on the same mount.
- When a folder that A knows is renamed by B, A gives up the server's file numbers for the whole mount and says so in the kernel log.
  From then on everything is right, until the next mount.
- With Samba the edit must come through the share. An edit on the server's own disk: right, 5 of 5. Most likely because Samba then reports another "created" date and A
  takes it for another file. I did not trace that.
  With ksmbd an edit on the server's own disk is enough (5 of 5), so one Linux client is enough.
- I did not try Windows as the server, or as machine B.

## Who meets it

    needs all of these:
      a Linux machine with an SMB share, default options
      it read a file, and somebody else then changed it and renamed or moved it
      a script on the Linux machine opens the new name directly
    then: every time

Scripts do that: "new job, the file is `done/123.txt`", a search in yesterday's rotated log, a page that serves `final` files.
A person who clicks through folders does not meet it, because the folder is listed first.
Shares where every file has one name for life never meet it.

**Until it is fixed:** mount with `noserverino` (0 wrong of 12) or `cache=none` (0 wrong of 12). `actimeo=0` does **not** help (12 of 12 wrong).

## Model

`model/OldPages.tla`: one file, B may save and may rename, A opens by the name it knows or by a new one.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 20 | A reads text 1 while the server has text 2, 7 states |
| `fixed.cfg` | 20 | holds |

## Trial fix

A random test (two machines, one folder, about 15,000 calls a run, attribute cache off, the two other SMB fixes of this hunt in place) still
found damaged files on ksmbd with this gap open, for example one byte of B turned to zero after B renamed the file. With this fix, the same two
seeds: 0 damaged in 31,315 calls.


`fix-sketch.diff`: `cifs_open()` and `cifs_atomic_open()` look at the mark before they use the server's promise. Two calls of a function that is there already.
The 2021 repair did the same for SMB 1. A sketch, not a patch: I did not check what it costs, and `mmap` only through these tests.

## Run it

Needs root, `samba`, `cifs-utils`, python3. Everything runs on one machine, two network name spaces play the two machines.

    sudo python3 new_name.py samba 5
    sudo python3 new_name.py samba 5 noserverino

By hand, with the share in `/share` on both machines and `ssh B` working:

    ssh B "seq 1000 > /share/a.log"
    cat /share/a.log | wc -l                                      1000
    sleep 2; ssh B "seq 1000 >> /share/a.log; mv /share/a.log /share/a.log.1"
    sleep 2; tr -d '\0' < /share/a.log.1 | wc -l                  2000 is right

## Your turn (no answers here)

1. In the steps table, let A run `ls -l` between step 3 and step 4. Which row changes, and who does the work of the missing call?
2. A reads the new name twice. Write the table for the second time. Which function runs now that did not run before?
3. B renames without editing. The mark is not set. Is that a mistake, too?
