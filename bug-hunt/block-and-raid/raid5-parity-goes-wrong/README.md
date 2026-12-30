# RAID 5 parity goes wrong, and untouched files come back as garbage

State: reproduced on Linux f69035c81d7 (Dec 29, 2026) with emulated disks. No crash and no power cut needed.
No report of this harm found. The gap behind it was named by developers in May 2023 and left open, see "Known so far".

## Two beliefs about one page

RAID 5 has a switch, `skip_copy`. Off by default. Tuning guides for fast disks turn it on, because writes get faster.
With it, the array reads the user's page twice: once for the parity, once for the disk. So the page must hold still in between.

| Who | Belief | Where | Since |
|---|---|---|---|
| RAID 5 | "I set the hold-still flag on my device, so pages hold still from now on" | `raid5_store_skip_copy()`, `drivers/md/raid5.c` | May 2014 (d592a9969141) |
| File system | "I read that flag when I was mounted. It does not change" | `setup_bdev_super()`, `fs/super.c` | Sep 2020 |
| The array's own device file | "I read that flag when the device was created" | `bdev_add()`, `block/bdev.c` | after Sep 2020 |

Until Sep 2020 the flag was read at every page change, so the switch worked at once. Then it became a copy taken at mount time.
The new reader came 6 years after the switch. 6 more years have passed.

## Steps, with real values

Five disks. One row = 4 data blocks + 1 parity block. Busy block B is on disk 1, quiet block Q on disk 2. Take parity = B + Q.

| Step | B in memory | used for parity | B on disk | Q on disk | parity on disk |
|---|---|---|---|---|---|
| 1. File system mounted. `echo 1 > /sys/block/md0/md/skip_copy` | 0 | | 0 | 1 | 1 |
| 2. Program writes B = 1. Write to disk begins | 1 | 1 | 0 | 1 | 1 |
| 3. Program writes B = 2. Nothing makes it wait | **2** | **1** | 0 | 1 | 1 |
| 4. Disk takes the page | 2 | 1 | **2** | 1 | 1 + 1 - 0 = **2** |
| 5. Later writes add their difference to the wrong parity | | | 2 | 1 | 2, should be 3 |
| 6. Disk 2 is lost. Q is rebuilt as parity - B | | | 2 | lost | Q = 2 - 2 = **0**, was 1 |

Q was never written after step 1. It comes back wrong, with no error.

## Measured

64 MB file. 15,872 quiet pages, written once and synced. A few hot pages rewritten for 5 seconds while another thread syncs.
Then one disk is left out and the quiet pages are read.

| Case | Parity check `mismatch_cnt` | Wrong quiet pages, one disk missing |
|---|---|---|
| Switch on after mount (ext4) | 3896 | 287, 276, 292, 301, 305 for disks 0 to 4 |
| Switch on after mount (XFS) | 3912 | 282 |
| Switch on, then the whole device used without a file system | 4048 | 299 |
| Switch on before mount (ext4) | 0 | 0 |
| Switch never on | 0 | 0 |
| Switch on after mount, trial fix | 0 | 0 |

With all disks present every page reads fine. So nobody notices until a disk dies.

Plain programs do it too: 4 programs appending lines to logs, one `sync` a second, 25 seconds.
`mismatch_cnt` 40 with fast disks, 120 with 5 ms disks, 0 when the switch came before the mount.

## Who meets it

- RAID 5 with 5 or more disks and `skip_copy` turned on while the file system is mounted. The setting is lost at every restart,
  so people put it in a start-up script, and many of those run after the mounts.
- With 3 or 4 disks, and RAID 6 with 6, I saw 0. Those rebuild the parity from the data on each small write, which heals it.
- Anyone who uses `/dev/md0` itself with `skip_copy` (a virtual machine with a write-back cache, for example), in any order.
- Then it needs a dead disk, or a rebuild onto a new one, which writes the garbage down for good.

If you use this switch: turn it on before the mount. `echo repair > /sys/block/md0/md/sync_action` rewrites the parity from
the data, and only helps while all disks are still there.

## Trial fix

Refuse the switch with "busy" while the array is open, and set the flag on the array's own device file.
See `skip_copy_fix` in `../test-machine/test-kernel.patch`. A sketch, not a finished patch.

## Known so far

- May 2023, thread "mm: always respect QUEUE_FLAG_STABLE_WRITES on the block device": the author says a change of the flag has no
  effect after the mount. One answer: "Since this flag is only modifiable for debugging purposes, I think I'm OK with it not
  affecting already-mounted filesystems." RAID 5 is not mentioned. It changes the flag in normal use, so that belief is false.
- I found no report that names `skip_copy` and wrong parity together. I searched four times. The kernel list archive itself was not open to me.

## Not checked

- Real disks. Older kernels. How many people use the switch.
- Swap on such an array takes a copy of the flag at `swapon` too. Read, not tested.
- btrfs switches holding still off for files without checksums, whatever the disk asks. One short run gave 0 mismatches. Open.

## Model

`model/HoldStill.tla`, run with `../test-machine/check-models.sh`.

| Case | Expected | Result |
|---|---|---|
| Known danger: nobody tells the file to hold still | fails | fails |
| Before Sep 2020: asked at every change | holds | holds |
| Today: asked once at mount | fails | fails in 7 states |
| Today, and the switch is refused while mounted | holds | holds |

Run: `../test-machine/run.sh repro.sh 1500M 110`. The same for `control-before.sh`, `control-never.sh`, `whole-device.sh`,
`plain-logs.sh` and `trial-fix.sh`.
