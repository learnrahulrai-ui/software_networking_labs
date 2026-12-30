# RAID 1 moved to bigger disks: after a restart the old disks are back, with the old files

State: reproduced every time with mdadm 4.3 (Ubuntu 24.04) and mdadm 4.6 (Dec 2026), all settings at their defaults, small emulated disks.
No report found in three searches. Some pages could not be opened, so this is not proven new.
The place is the `mdadm` program, not the kernel.

You swap the disks of a mirror for bigger ones, then grow the array to the new size. The old disks are out of the array but still plugged in.

- **At the next restart** the array can start from an old disk. Everything saved since the swap is gone from view.
- **No error stops the start.** There is one line on the console, and the array shows as degraded.
- **New files go to the old disk** from then on. The new disks still hold the lost files.

## Two beliefs about one state

The state: two sets of disks carry the same array ID. One is old.

| Who | Belief | Where |
|---|---|---|
| Comparing two disks | "Members of one array always agree on size, level and number of disks. If not, the second one does not belong here" | `compare_super1()`, `super1.c`, 2005 |
| Grow | "Size and number of disks may change. The count of changes tells which disk is newer" | `mdadm --grow`, and `count_active()` in `Incremental.c` |

The first question is asked before the second. So nobody looks at which disk is newer. The first disk that shows up wins.

## Steps, with real values

Two old disks of 64 MB, two new ones of 128 MB. The count is the array's own count of changes.

| Step | Old disks | New disks | What you see |
|---|---|---|---|
| 1. 40 "January" files, ledger says 100 | size 63 MB | | right |
| 2. `mdadm --replace` both disks, `--remove` the old ones | count 21 and 27, stays so | | right |
| 3. `mdadm --grow --size=max`, `resize2fs` | size 63 MB | **size 127 MB**, count 40 | right |
| 4. 40 "June" files, ledger says 900 | | | 80 files, 900 |
| 5. Restart. Disk 0 shows up first | taken | | |
| 6. The new disks show up | | "metadata mismatch", **refused** | |
| 7. 30 seconds later the timer starts what is there | runs, 1 of 2 | not used | **40 files, ledger says 100, 56 MB** |

The commands in steps 5 to 7 are the ones in Ubuntu's own files: the udev rule, the early boot loop and `mdadm-last-resort`.

## Measured

| Case | After the restart |
|---|---|
| Old disks show up first | 0 of 40 June files, old ledger |
| One old disk first, new disks in between | the same |
| Only one old disk left in the box | the same |
| New disks show up first (control) | all right |
| Swap without a grow, old disks first (control) | all right, the newer disks win |
| Another change: one disk swapped, later a third mirror added | 0 of 40 March and 0 of 40 June files |
| RAID 5, one disk swapped, later a fourth disk added | the array does not start at all |
| `mdadm --assemble --scan`, any order | refuses: "assembly aborted" |
| Trial fix, old disks first | all right |

Then I added the new disks back to the running old one, as a user would. mdadm said "re-added", without a warning, and showed `[UU]`.
Nothing was copied: 71 of 16,128 blocks differ between the two disks now used as one. Reads can give old or new blocks.
That is the second find, `../split-mirror-called-in-sync/`. The two make each other worse.

## Who meets it

- Anyone with an `mdadm` mirror who moves to bigger disks with the array running, does not wipe the old disks, and restarts with
  at least one still plugged in. Home servers and small servers do this.
- The usual guide says to unplug the old disks and keep them as a backup. Whoever unplugs them first does not meet it.
- The order of the disks decides. Old disks often sit on the lower ports. I did not measure how often they come first.

If it hits you: do not write, do not add disks. Stop the array, unplug the old disks, start again. The new disks still have everything.

## Trial fix

`trial-fix-mdadm.patch`: leave the size out of the comparison. The kernel then keeps the disk with the higher count and drops the old ones.
It covers only the size. Number of disks, level and chunk size need the same care. A sketch, not a finished patch.

## Dates

- The comparison: May 2005 (82d9eba6). Starting disk by disk: 2006 to 2008. `--replace`: Oct 2012 (70c55e36).
- Still the same in the newest mdadm source, Dec 2026.

## Not checked

- A real restart of a real computer. I ran the same commands in the same order in a test machine.
- Other distributions, other metadata versions, disk boxes that use mdadm inside.

## Model

`model/WhoIsNewest.tla`, run with `../test-machine/check-models.sh`.

| Case | Expected | Result |
|---|---|---|
| Check of the model: the first disk always wins | fails | fails |
| mdadm today, swap without a grow | holds | holds |
| mdadm today, swap and grow | fails | fails |
| The newer count wins | holds | holds |

Run: `../test-machine/run.sh repro-bigger-disks.sh 1500M 90`. The same for the others, each has its log next to it.
`fix-bigger-disks.sh` needs mdadm built with the patch, as `../test-machine/mdadm-fix`.
