# btrfs: defragment a folder, and the database in it kills itself

State: reproduced on Linux f69035c81d7 (Dec 29, 2026) with a real MariaDB 10.11 server and its default settings. Emulated disk that never failed.
No report and no fix found in four searches. A twin of this bug was fixed on Nov 18, 2026, in another function.

`btrfs filesystem defragment -r` is a tidy-up command, made to be run on live files.

- **Database:** its next save gets "I/O error". MariaDB then stops itself on purpose: `[FATAL] InnoDB: fdatasync() returned 5`.
- **Disk image with a file system in it:** the inner file system turns read-only. Nothing in it can be saved any more.
- **The data is fine.** 0 wrong blocks in every check. Only the alarm is false.

## Two beliefs about one state

The state: a direct write is on its last step. The data is on the disk, the extent record is gone, but the write has not ended yet.

| Who | Belief | Where |
|---|---|---|
| Defragment | "No extent record in this range any more, so nobody else is busy here. I load the page and mark it changed" | `defrag_prepare_one_folio()`, `fs/btrfs/defrag.c` |
| End of a direct write | "A changed page in my range? Then somebody mixed both ways of writing. I report a possible corruption and make the next fsync fail" | `iomap_dio_complete()`, then `dio_warn_stale_pagecache()`, `mm/filemap.c` |

Each is right alone. Together they raise an alarm about the file system's own housekeeping.

## Steps, with real values

A file of 64 MB in a folder without copy-on-write. Page 100 is one 4 KB page of it.

| Step | Extent record of page 100 | Direct write | Page 100 in cache | Error mark on the file |
|---|---|---|---|---|
| 1. The database sends a direct write and goes on | there | running | dropped | none |
| 2. The disk is done | **gone** | **still running, last step waits for a worker** | none | none |
| 3. Defragment looks: no extent record. Loads the page, marks it changed | gone | still running | **changed** | none |
| 4. The worker does the last step: drop page 100. It can not | gone | ended, 4096 bytes written | changed | **I/O error** |
| 5. The database calls `fdatasync()` | | | written later, right data | read once: **error 5** |
| 6. The database aborts | | | | none |

## Measured

| Case | Result |
|---|---|
| MariaDB, 40 passes of defragment, 8 runs | the server killed itself in 4 runs. In 1 more the error mark was set, the server had not asked yet |
| Same with the trial fix, 8 runs | 8 of 8 servers alive, no error mark |
| ext4 inside a disk image, direct writes, 5 runs | 3 runs turned it read-only, on pass 4, 5 and 17 |
| Same with the trial fix, 3 runs | 3 of 3 fine |
| Same image with copy-on-write on | not hit in 30 passes, 1 run |
| Data checked afterwards, 3 runs | 0 of 56,309 blocks wrong |

## Who meets it

All of these together:

- btrfs, and the file has copy-on-write turned off. SUSE's manual says that `/var` is set up that way, and databases live in `/var/lib`.
  libvirt also turns it off for its image folder on btrfs. Elsewhere people do it by hand, it is the usual advice for databases and images.
- The program uses direct writes that do not wait. MariaDB does by default since 10.6. A virtual machine does with `cache=none`.
- Somebody runs defragment on that folder while the program works. It is not run by default.

So: not most Linux users. A MariaDB server on openSUSE or SLES needs no changed setting at all, only the command.
Files with copy-on-write are safe in this kernel, because their direct writes go through the page cache since 2025. Older kernels: not checked.

It is a matter of timing. My files were 60 to 180 MB. A bigger file gives more chances in one pass. That is a guess, not measured.

## Trial fix

One line in `btrfs_defrag_file()`, after the file is locked: wait until all direct writes have ended (`inode_dio_wait()`). New ones can not start
while the file is locked. The November fix does the same in `btrfs_truncate_block()`. See `defrag_dio_fix` in `../test-machine/test-kernel.patch`.

## Dates

- The error mark after a direct write: 2017. btrfs moved to the common direct write code in 5.10, 2020. Read from the history, not run.
- Nov 18, 2026, 43a288219c: "btrfs: wait for async dio before dirtying folio in btrfs_truncate_block()". Its text looks at truncate, fallocate and
  reflink. Defragment is not named.
- ext4, ext2, ntfs and exfat got fixes of the same family between Jun and Oct 2026, for other steps.

## Not checked

- A real disk. Older kernels. MySQL, PostgreSQL. The `autodefrag` mount option, which calls the same function.

## Model

`model/TwoFinishLines.tla`, run with `../test-machine/check-models.sh`.

| Case | Expected | Result |
|---|---|---|
| Known bug: truncate before Nov 2026, waits for nothing | fails | fails |
| Defragment today, waits for the extent record | fails | fails in 6 states |
| Wait for the whole direct write | holds | holds |

Run: `../test-machine/run.sh repro-database.sh 2600M 140`, `../test-machine/run.sh repro-image.sh 1800M 90`. The same for `fix-*.sh` and the control.
It may take a few runs. The database test needs `mariadb-server-core` and `mariadb-client-core`.
