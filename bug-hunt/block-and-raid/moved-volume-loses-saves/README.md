# A moved volume stops passing on "save now"

State: reproduced on Linux f69035c81d7 (Dec 29, 2026) with emulated disks. No report found for this harm. Not tried on real disks.

## Two beliefs about one fact

The fact: does the disk below keep written data in memory that a power cut erases?

| Who | Belief | Where |
|---|---|---|
| Upper volume (encryption) | "I looked when I was set up. No such memory. A save command is not needed" | `dm_table_set_restrictions()`, `drivers/md/dm-table.c` |
| Lower volume (LVM) | "I looked again after the move. There is such memory now" | same function, run again for the lower volume only |

Nobody tells the upper volume. `submit_bio_noacct()` in `block/blk-core.c` then drops every save command at the top.

## Steps, with real values

| Step | LVM volume | Encrypted volume on it | Save commands seen by the disk |
|---|---|---|---|
| 1. Volume on disk A, which keeps all it accepts | write through | write through | |
| 2. `pvmove` A to B. B has a volatile cache | **write back** | **write through** (stale) | |
| 3. All data so far made safe on B | write back | write through | 1 |
| 4. Write 5 files of 1 MB, `sync` each | write back | write through | still 1 |
| 5. Power cut | | | |
| 6. Files left | | | **0 of 5** |

Control: the same, but the encrypted volume's table is loaded again after step 2. Save commands go from 3 to 18. 5 of 5 files kept.

## Who meets it

- Encryption on top of LVM, and a move from a disk without a volatile cache (many server SSDs, RAID cards) to one with it.
- Once per disk replacement. It then lasts until a restart or until the upper volume is set up again.
- Data is lost only if power fails before the disk writes its memory out by itself, usually seconds.

## Checked

- `sync` returned success each time.
- Flag read from `/sys/block/*/queue/write_cache` at each step.
- LVM 2.03.16. A thin pool in the same group kept a stale flag too, but thin volumes flush the data volume directly, so no loss there.

## Not checked

- Real disks. The emulated disk never writes its memory out by itself, a real one does.
- `cryptsetup`. The encrypted volume was made with `dmsetup`, the table type is the same.
- That limits do not travel upward may be known to developers in general. I found no report of lost saves.

## Dates

- The place that drops save commands asks the top device's flag since Sep 2010 (1e87901e189c, "block: filter flush bio's in __generic_make_request()"). 16 years ago.

## Model

`model/StaleFlag.tla`, run with `../test-machine/check-models.sh`. No known fixed bug of this exact shape was at hand, so the
two directions that must be safe serve as the check on the model.

| Case | Expected | Result |
|---|---|---|
| Safe disk to safe disk | holds | holds |
| Volatile disk to safe disk | holds | holds |
| Safe disk to volatile disk, today | fails | fails in 5 states |
| Same, and the upper volume is told | holds | holds |

Run: `../test-machine/run.sh repro.sh` and `../test-machine/run.sh control.sh`.
