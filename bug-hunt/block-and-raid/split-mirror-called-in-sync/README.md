# RAID 1: both halves ran alone once. Add the missing one back, and it is called up to date without a copy

State: reproduced every time on Linux f69035c81d7 (Dec 29, 2026), with mdadm 4.3 and 4.6. Emulated disks.
No report of this case found in four searches. A close relative was reported and fixed in Aug 2006, see Dates. The mailing list archive could not be searched.

- **What you do:** `mdadm /dev/md0 --add /dev/sdb`, the normal command to repair a mirror.
- **What you see:** "re-added", both disks up, `[UU]`, "recover done" at once.
- **What you have:** two disks with different content, used as if they were equal. A read gets one or the other.

## Two beliefs about one state

The state: a half that comes back has a count of changes as high as the running array, or higher.

| Who | Belief | Where |
|---|---|---|
| Kernel, disk comes back | "Its count is not lower than mine, so it missed nothing. No copy needed" | `super_1_validate()`, `drivers/md/md.c`, then `raid1_add_disk()`, `drivers/md/raid1.c` |
| Start of a mirror | "One half is enough to run. Count up" | the timer that starts a degraded array |

A count says how much happened. It does not say to whom. Each half counted its own changes.

## Steps, with real values

Two disks A and B, ext4, 200 files of 60 KB.

| Step | Count A | Count B | Content |
|---|---|---|---|
| 1. Healthy mirror, stopped | same | same | equal |
| 2. A loose cable: one start with only B. 30 new files, 16 changed | | 23 | B is ahead |
| 3. The other cable: one start with only A. 30 other new files | 22 | 23 | **each has its own changes** |
| 4. B is back. `mdadm /dev/md0 --add` B | 22 | **23, not lower** | **no copy made** |
| 5. `/proc/mdstat` | | | `[2/2] [UU]` |
| 6. Compare both disks | | | **924 of 32,512 blocks differ** |

## Measured

| Case | Blocks that differ | Files saved on the running half that read wrong | Untouched files that read wrong |
|---|---|---|---|
| RAID 1, each half ran alone once | 924 | 30 of 30 | 16 of 200 |
| B ran alone three times | 1889 | 30 of 30 | 48 of 200 |
| RAID 10 with two disks | 924 | 17 of 30 | 14 of 200 |
| Newest mdadm, 4.6 | 924 | 30 of 30 | 16 of 200 |
| Change map ("bitmap") on (control) | 0 | 0 | 0 |
| Only one half ever ran alone (control) | 0 | 0 | 0 |
| Trial fix | 0 | 0 | 0 |

`fsck` complains, but it sees one half or the other, block by block. Letting it repair would write a mix of both.

## Who meets it

- Mirrors without a change map. mdadm 4.3 on Ubuntu turned it on by itself at 120 GB and left it off at 60 GB. So this is mostly
  small arrays, like the system disk. mdadm 4.6 asks, and "no" is no.
- Each half must have run alone at least once. Loose cables or a flaky port do that. So does taking one disk out of a mirror,
  starting it in another computer to look at it, and putting it back.
- Then the usual repair command is enough.

Rare for one person. It is the kind of evening where the mirror should have helped.

If you are not sure: `mdadm --zero-superblock` on the disk you do not want to keep, then `--add`. That forces a full copy.

## Trial fix

A disk lists who was in the array when it last ran. If the coming disk says that a member running now was gone, it ran without it.
Then copy everything. Also copy when its count is higher. See `split_fix` in `../test-machine/test-kernel.patch`. A sketch, not a finished patch.
9 runs with it ended with 0 differing blocks. After one of them the test machine crashed in an unrelated part (a timer thread).
It did not happen again and I can not explain it.

## Dates

- 2006: re-adding without a change map was allowed, so that disks can join one by one at start.
- Aug 2006: reported that a removed disk came back without a copy after the array changed. Then the count had not gone up while degraded.
  That was fixed. The fix relies on the removed disk staying still.
- Starting a mirror already handles two such halves: it keeps one and refuses the other. Only adding later does not ask.

## Not checked

- Real disks. Old metadata (0.90). Whether a report exists on the mailing list.

## Model

`model/TwoHalves.tla`, run with `../test-machine/check-models.sh`.

| Case | Expected | Result |
|---|---|---|
| Known bug, before Aug 2006 | fails | fails |
| Since 2006, only one half ran alone | holds | holds |
| Today, both halves ran alone | fails | fails |
| Ask the coming half who it saw | holds | holds |

Run: `../test-machine/run.sh repro.sh 1500M 90`. The same for `repro-raid10.sh`, `control-*.sh` and `fix.sh`, each has its log next to it.
