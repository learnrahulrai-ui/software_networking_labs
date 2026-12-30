# LVM RAID: one more command while it changes shape, and the volume fills with wrong pages

State: reproduced on Linux f69035c81d7 (Dec 29, 2026) with LVM 2.03.16 and emulated disks. No crash, no power cut, no disk error.
No report found in three searches.

LVM can add stripes to a RAID volume, or change the stripe size, while it is mounted. That moves every block and takes hours on big disks.
If you change its speed limit in that time, or a backup job takes a snapshot, fresh and old data is overwritten with other data.
Nothing is reported. `fsck` says the file system is clean.

## Two beliefs about one fact

The fact: how far has the move got?

| Who | Belief | Where |
|---|---|---|
| New table | "I read the position from disk when I was loaded. It is still right when I take over" | `raid_ctr()`, `super_init_validation()`, `drivers/md/dm-raid.c` |
| Old table | "I am live until I am suspended, so I go on moving" | same driver, the table in use |

LVM loads the new table first, then stops the old one, then lets the new one take over. The old one moves on in between.
The new one starts again from the old position. It reads moved blocks at their old place, and copies old places over new data.

## Steps, with real values

| Step | Old table | New table | Position on disk |
|---|---|---|---|
| 1. `lvconvert --stripes 3 vg/x` | moving | | rising |
| 2. `lvchange --maxrecoveryrate 9000 vg/x` loads a table | moving | "position is 24576" | 24576 |
| 3. LVM is still busy | moving, a program writes too | 24576 | 61056 |
| 4. Old one stopped, new one takes over | gone | starts at **24576** | 61056 |
| 5. Blocks 24576 to 61056 | | moved a second time, from places that hold other data by now | |

24576 and 61056 are from one of my logs (the trial fix prints both).

## Measured

RAID volume of 120 MB, ext4, a 90 MB database file of 23,040 pages. Four writers change random pages, each write synced.

| Case | Damaged pages |
|---|---|
| RAID 5, 2 to 3 stripes, one speed change | 2565, and 2093 in a second run |
| RAID 5, 2 to 3 stripes, snapshot made and removed | 2115 |
| RAID 6, 3 to 4 stripes, one speed change | 1356 |
| RAID 5, stripe size 64 to 128 KB, one speed change | 127 |
| RAID 10, one speed change | 0 in one run. Not proven either way |
| RAID 5, no second command (control) | 0 |
| Trial fix, speed change and snapshot | 0 and 0 |

Only 250 to 550 pages were written in each run. So most damaged pages were never touched by the writers.
With no writes at all I saw no damage.

## Who meets it

- Nobody knows how many. My guess is few: people with LVM RAID 5 or 6 who add stripes or change the stripe size.
- Of those, everyone who runs a second LVM command on that volume before the move is done. Default settings, no special hardware.
- The two commands I tested are ordinary: raising the speed limit because the move is slow, and the nightly snapshot of a backup job.
- The snapshot fails with "Manual intervention required" and leaves the volume stopped. The usual ways out (`lvremove` of the
  snapshot, `dmsetup resume`) then do the damage.

If you are in this state now: do not touch the volume with any LVM command until `lvs -o copy_percent` says 100.
`lvextend` is refused by LVM. `lvrename` and `lvchange --refresh` did no damage in my tests.

## Trial fix

Before the new table goes live, read the position from disk again. If the move has ended, refuse with an error.
See `reread_fix` in `../test-machine/test-kernel.patch`. A sketch: only RAID 4, 5, 6. LVM could also refuse, as it does for `lvextend`.

## Not checked

- Real disks. Newer LVM versions, which may refuse the snapshot. Older kernels.
- When the gap began. LVM got this kind of move in 2017.

## Model

`model/TwoTables.tla`, run with `../test-machine/check-models.sh`.

| Case | Expected | Result |
|---|---|---|
| Today: load, move on, take over | fails | fails in 5 states |
| Look again when taking over | holds | holds |
| Stop the mover before the load | holds | holds |

Run: `../test-machine/run.sh repro-speed.sh 1500M 90`. The same for `repro-snapshot.sh`, `control.sh`, `raid6.sh`, `raid10.sh`,
`stripesize.sh`, `fix-speed.sh`, `fix-snapshot.sh`. Each has its log next to it.
