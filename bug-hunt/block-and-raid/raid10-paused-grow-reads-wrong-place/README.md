# RAID 10: pause a grow, and every block already moved reads wrong

State: reproduced on Linux f69035c81d7 (Dec 29, 2026) with emulated disks. Happens every time. No report found in five searches.

Growing a RAID 10 by one disk moves every block to a new place. That takes hours or days on big disks.

- **Pause it:** files that were already moved read as other data. Writes go to the wrong place and destroy other blocks.
- **Restart the computer in the middle:** on Ubuntu, and on Debian by the same package file, the file system is not found any more.
- **Start it read-only to rescue data:** same wrong data.

## Two beliefs about one state

The state: the array is half moved. Moved blocks are read with the new data offset, the others with the old one.

| Who | Belief | Where |
|---|---|---|
| Block lookup | "If no reshape is running, nothing is half moved. Use the old offset" | `choose_data_offset()`, `drivers/md/raid10.c` |
| Sync code | "The worker stopped, so I clear the 'reshape is running' flag" | `md_reap_sync_thread()`, `drivers/md/md.c` |

`conf->reshape_progress` still says how far the move got. RAID 5 asks that value (`use_new_offset()`). RAID 10 asks the flag.

A promise that does not hold: in Aug 2014 the RAID maintainer was asked how to pause a reshape. He gave the command below and called it
"perfectly safe", if the data offset is adjusted during the move. That is the very case that breaks on RAID 10.

## Steps, with real values

RAID 10, 4 disks to 5, chunk 64 KB, old data offset 2048 sectors, new one 1920. So the place shifts by 128 sectors = 16 pages per disk.
Page n holds the number n.

| Step | Moved so far | "Running" flag | Offset used for page 0 | Page 0 reads as |
|---|---|---|---|---|
| 1. `mdadm --grow /dev/md0 -n 5` | 37376 sectors | on | 1920 | 0 |
| 2. `echo frozen > /sys/block/md0/md/sync_action` | 37376 | **off** | **2048** | **32** |
| 3. Read all moved pages | 37376 | off | 2048 | 4704 pages wrong, of about 4672 moved |
| 4. Write page 0 again | 37376 | off | 2048 | goes on top of page 48 |
| 5. `echo reshape > sync_action`, wait for the end | all | on, then off | 1920 | 0 |
| 6. Read all | | | | **256 pages still wrong**: page 48 holds 0, page 49 holds 1, ... |

## Measured

| Case | Result |
|---|---|
| Pause, quiet data | 4704 of 20480 pages wrong while paused, right again after |
| Pause, then write 1 MB | 256 pages wrong for good |
| 60 files on ext4, pause for 3 seconds, other files being written | 36 of 60 files read wrong while paused. 1 file wrong for good |
| Restart in the middle, Ubuntu's own setting | array starts as "read-auto", `mount` says "bad superblock", 0 of 60 files |
| `mdadm --assemble --readonly` in the middle | 4672 pages wrong |
| Grow without a pause (control) | all right |
| All four with the trial fix | all right |

## Who meets it

- Anyone who grows a RAID 10 with `mdadm --grow -n` and restarts before it is done. Ubuntu 24.04 ships
  `/etc/modprobe.d/mdadm.conf` with `options md_mod start_ro=1`. Arrays then start read-only until the first write.
  Mounting reads first. It reads the superblock from the wrong place, fails, and never writes. So it stays stuck.
- Anyone who pauses a grow to get speed back in work hours. The command is the usual advice.
- For a moment, also `echo idle > sync_action`. A random test with writes hit wrong reads and lost writes every time.
- A disk that fails in the middle of a grow also stops the worker for a moment. I tried 2 times and saw no damage. Not proven.

If you are in this state now: do not run `fsck`, do not write. `mdadm --readwrite /dev/md0` starts the move again, and reads are
right from then on. That worked in my test.

## Trial fix

Ask how far the move got, not whether the worker runs. Three more places ask the same wrong question: the write path that saves the
position first, and trim, twice. See `reshape_fix` in `../test-machine/test-kernel.patch`. A sketch, not a finished patch.

## Dates

- RAID 10 reshape came in 2012 (3ea7daa5d7fd, "md/raid10: add reshape support"). 14 years ago.
- Repairs around it this year (Jul, Aug and Nov 2026) touch other parts: buffer sizes, the new bitmap, a refused shrink.
- 2023 brought a fix for "data corruption for raid456 when reshape restart while grow up". RAID 5 and 6 only.

## Not checked

- Real disks. Older kernels. RAID 10 made by LVM, which uses the same code.
- Whether Debian ships the same file today. The Ubuntu file points to a Debian bug report as its reason.

## Model

`model/HalfMoved.tla`, run with `../test-machine/check-models.sh`.

| Case | Expected | Result |
|---|---|---|
| Check of the model: always use the old place | fails | fails |
| RAID 10 today, one pause | fails | fails in 4 states |
| Ask for the progress, as RAID 5 does, with pauses and restarts | holds | holds |

Run: `../test-machine/run.sh repro-pause.sh 1500M 100`. The same for `repro-files.sh`, `repro-restart.sh`, `repro-readonly.sh`,
`control-no-pause.sh` and `fix-*.sh`. Each has its log next to it.
