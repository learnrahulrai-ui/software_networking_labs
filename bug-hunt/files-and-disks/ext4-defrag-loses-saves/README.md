# ext4: a saved write is lost in a power cut, because the file was just defragmented

**Status:** reproduced on Linux f69035c81d7 (Dec 29, 2026), 6.18.44, and Ubuntu's 6.8.0-163.
No earlier report found (two web searches; lore.kernel.org refused access). Not sent.

**Harm:** a program saves, gets "success", the power fails, and the save is gone. The file looks healthy.
PostgreSQL with default settings lost orders that it had already confirmed.

**Class:** stale decision (3 of 5).

## The two beliefs

Every ext4 file remembers a number: *the journal step that a save must wait for*.
If that step is already on the disk, `fdatasync()` has nothing to wait for.

| Where | It believes |
|---|---|
| `ext4_fsync_journal()`, Dec 8, 2009 (b436b9bef84d) | whoever changes where the file lives writes the number |
| `EXT4_IOC_MOVE_EXT`, the defragmenter's call, Jun 17, 2009 (748de6736c1e) | I only move blocks. The content is the same, so no save is involved |

The number came six months after the defragmenter. The defragmenter was never told.

The same hole was closed for other calls, one at a time:

| Date | Commit | Closed for |
|---|---|---|
| May 29, 2017 | 67a7d5f561f4 | punch a hole, zero a range, shift a file |
| Dec 3, 2017 | c894aa97577e | reserve space (`fallocate`) |
| still open | | **move blocks** |

## Steps

One block of a file. Journal step 4 is on the disk, step 5 is open.

| Step | Who | Block lives at (memory) | Block lives at (disk) | Number in the file | Place 1 | Place 2 |
|---|---|---|---|---|---|---|
| 0 | | 1 | 1 | 3 | old | junk |
| 1 | defragmenter copies and swaps, in step 5 | **2** | 1 | **3** (should be 5) | old | old |
| 2 | program writes "NEW" | 2 | 1 | 3 | old | **NEW** |
| 3 | program calls `fdatasync()`. 3 is done, 4 is done: nothing to wait for | 2 | 1 | 3 | old | NEW |
| 4 | "saved" | 2 | 1 | 3 | old | NEW |
| 5 | power cut before step 5 closes | | **1** | | **old** | NEW, but nobody knows |

**The hard step is 1:** the move is correct by itself. The content is safe at every moment. Only a *later* save is hurt.

## Result, newest kernel

Each try: a file in pieces, `e4defrag`, one 4 KB save, the disk as it is at that instant, mount, read.

| Save | After `e4defrag` | Without `e4defrag` | With the trial fix |
|---|---|---|---|
| write + `fdatasync()` | lost **10 of 10** | 0 of 10 | 0 of 10 |
| `O_DSYNC` write | lost **10 of 10** | 0 of 10 | 0 of 10 |
| direct `O_DSYNC` write | lost **10 of 10** | 0 of 10 | 0 of 10 |
| write + `fsync()` | 0 of 10 | | 0 of 10 |

`fsync()` is safe by luck: the write changes the file's time stamp, and `fsync()` waits for that too.

## A real database

PostgreSQL 16, default `wal_sync_method = fdatasync`, on a disk whose free space is in small holes.
`e4defrag` runs on the log folder, then a few orders are committed, then the power goes.

| Run | Power cuts | Orders lost each time |
|---|---|---|
| `e4defrag` ran before | 6 | **15, 16, 9, 4, 7, 12** |
| no `e4defrag` | 5 | 0, 0, 0, 0, 0 |
| `e4defrag` ran, kernel with the trial fix | 6 | 0, 0, 0, 0, 0, 0 |

First line of the first run: PostgreSQL confirmed 515 orders. After the power cut there were 500.

PostgreSQL starts again without any error. It can't know.

## Why nobody saw it on 6.16 to 6.18

Those kernels keep file data in bigger lumps (16 KB here). The old move code then hit "busy" on the second block of each lump
and closed the journal step to get on. 60 extra steps for a 320 KB file. That hid the hole, except for the last block:

| 6.18.44, 320 KB file | Lost |
|---|---|
| save to block 10 | 0 of 10 |
| save to the last block, 79 | **10 of 10** |

The move code was rewritten on Oct 13, 2025 (4589c4518f7, first in 6.19). It is never "busy" there, so the hole is wide open:
0 extra steps, every block. Ubuntu's 6.8 has no such lumps on ext4, so it is open there too.

## Who meets it

Only machines that run `e4defrag` (or another tool with the same call) on files in use, with a power cut within
about 5 seconds of a move. While the defragmenter works through a big file, there is always a fresh move.

    defragmenting a database for 10 minutes a week  = 10 / 10080 of the time
    one power cut or crash a year                   = 1 chance in 1000 a year

Rare for one machine. But the promise that breaks is the one databases are built on.

## Model

`model/MovedFile.tla`: one block, a mover, a program, a journal, a power cut at any moment.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 25 | "saved" but not on the disk, 4 steps |
| `asis-fsync.cfg` | 42 | fine |
| `fixed.cfg` | 54 | fine |

## Trial fix

`fix-sketch.diff`: after the swap, write the open step's number into both files. Two calls of a function that
every other block change in `extents.c` already makes. A sketch, not a patch.

## Run it

    gcc -O2 -o lost_save lost_save.c
    truncate -s 64M disk; mkfs.ext4 -q disk; sudo mount -o loop disk /mnt
    sudo ./lost_save /mnt/f DEFRAG        # says "saved", then stops this file system like a power cut
    sudo umount /mnt; sudo mount -o loop disk /mnt
    sudo ./lost_save /mnt/f CHECK

It stops only the scratch disk that you mounted. On 6.16 to 6.18, change `TARGET` to 63 (the last block).
`power_cut.py` takes a copy of the disk at one instant instead. It needs `dmsetup` and `e4defrag`.
`postgres.py` is the database test.

## Your turn (no answers here)

1. In the steps table, which single cell is wrong because of the bug?
2. The defragmenter also changes a second file, the donor. When could *its* number matter?
3. Why is `fsync()` safe here only by luck? Which line of the steps table would change?
