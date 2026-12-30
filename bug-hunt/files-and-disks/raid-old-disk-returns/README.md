# An old RAID disk comes back and is believed

**Status:** proven on Linux f69035c81d7 (Dec 29, 2026) and on stock Ubuntu 24.04 (6.8.0-163).
No earlier report found. Not sent to anyone.

**Harm:** one disk of a mirror holds old data. The array says `[UU]`, all good. No error, ever.

**Class:** stale decision (1 of 5).

## The four words

- **Mirror:** two disks, A and B, same data on both.
- **Mark:** one bit per chunk. It means "the missing disk did not get this write".
- **Event number:** the array adds 1 when a disk leaves or joins. Each disk remembers the last one it saw.
- **events_cleared:** one event number, written down when marks are wiped. A disk older than this number can't use the marks.

## The key phrase

`drivers/md/md.c`, `super_1_validate()`:

    /* If adding to array with a bitmap, then we can accept an
     * older device, but not too old.
     */
    if (ev1 < md_bitmap_events_cleared(mddev))
            return 0;

"Not too old" rests on one number. Who raises that number?

## Two beliefs

| Code | Since | Belief |
|---|---|---|
| `md.c super_1_validate()` | Jun 21, 2005 | If marks were wiped, `events_cleared` went up |
| `md-bitmap.c`, end of a write | Jun 28, 2008, a0da84f35b25 | Raise it when a write finishes on a healthy array |
| `md-bitmap.c __bitmap_end_sync()` | same file | Wipes marks when a rebuild passes a chunk. Raises nothing |

Before 2008 any status update on a healthy array raised the number.
The 2008 change moved it to one place, the end of a write.
Neither rule covers marks wiped by a rebuild.

The check is 21 years old, the place that raises the number 18.

## The steps, with the values from the test

Chunk size 1 MiB. We follow chunk 2.

| Step | What happens | A | B | C | Mark on chunk 2 | events_cleared | Event number on B |
|---|---|---|---|---|---|---|---|
| 1 | Write "1" | 1 | 1 | - | no | 18 | 18 |
| 2 | B drops out | 1 | 1 | - | no | 18 | 18 |
| 3 | Write "2" | 2 | 1 | - | **yes** | 18 | 18 |
| 4 | Spare C joins. The rebuild copies chunk 2 to C | 2 | 1 | 2 | **wiped** | **18** | 18 |
| 5 | At 50 % C is taken out | 2 | 1 | - | no | 18 | 18 |
| 6 | Restart with A alone | 2 | 1 | - | no | 18 | 18 |
| 7 | B is plugged back. Is 18 < 18? No. Accepted | 2 | 1 | - | no | 18 | 18 |
| 8 | Rebuild copies only marked chunks: 1 of 127. Done in 6 ms | 2 | **1** | - | no | 18 | new |

After step 8:

    [2/2] [UU]
    disk A holds 2, disk B holds 1
    mismatch_cnt 2048

    2048 sectors x 512 bytes = 1048576 bytes = 1 MiB = chunk 2

**The hard step is 4.** The mark is right to go: C has the data now.
But the mark was also the only note that B does not.

The array was busy the whole time: one write a second at 100 MiB.

## Why this example

One chunk, two values, 1 and 2. Any wrong read shows at once.
A 50 % rebuild, because a full one is mostly safe (next part).

## Three attacks on the same phrase

1. **C rebuilds fully, then leaves.**
   One write on the healthy array raises the number, and B is refused. Safe.
   No write in between: B is accepted with old data. `logs/idle-*.log`
2. **C leaves half way, no restart.**
   `conf->fullsync` is still 1 from C, so B gets a full copy. Safe by luck. `logs/no-restart-is-safe-*.log`
3. **C leaves half way, then a restart.**
   `fullsync` lived in memory only. Gone. Old data accepted. `logs/restart-*.log`

**The new lockless bitmap** (`--bitmap=lockless`, marked experimental) never raises the number at all.
There, attack 1 goes wrong even with writes in between. `logs/lockless-*.log`

## Every RAID level

Same steps, 20 MiB written while the disk was away, spare taken out at 55 %, restart, disk back.

| Level | Disks | State shown | Read back wrong | `mismatch_cnt` |
|---|---|---|---|---|
| RAID 1 | 2 | `[UU]` | **20 of 20 MiB** | 40960 |
| RAID 5 | 3 | `[UUU]` | **6.5 of 20 MiB** | 13312 |
| RAID 6 | 4 | `[UUUU]` | **5 of 20 MiB** | 15352 |
| RAID 10 | 4 | `[UUUU]` | 0, the good copy was read | 20480 |

RAID 1 and 10 can answer from either copy, so the next read may differ.
RAID 5 has no second copy to choose. It returns the old data.

Script and logs: `levels/`.

## Who meets it

Any mirror with the ordinary bitmap. `mdadm` asks for one when you make a mirror and recommends yes.

- A cable comes loose. The hot spare starts. The owner shuts down, fixes the cable, takes the spare out, adds the old disk.
- One idle master, two offsite copies, refreshed one after the other on the same day.

How often? A guess, not a measurement:

    1000 mirrors
    x 2 % a year lose a disk that is not really broken    = 20
    x 1 in 10 start a spare, then go back to the old disk =  2 a year

Rare for one person. Each time the data is wrong and nothing says so.

## A trial fix

`fix-sketch.diff`: when a rebuild wipes a mark, raise `events_cleared` too.
Same for the lockless bitmap, plus a second look at "is a disk missing?" after its long wait.

| Test | As it is | With the sketch |
|---|---|---|
| Half rebuild, restart, busy | old data | right |
| Full rebuild, idle | old data | right |
| Lockless, busy | old data | right |
| B out and straight back | right, few chunks copied | right, few chunks copied |

It is a sketch, not a patch: if B itself drops out again half way through its own quick
rebuild, it may now get a full copy where a short one was enough.

## The model

    java -cp tla2tools.jar tlc2.TLC -deadlock -config as-is.cfg OldDiskBack.tla
    java -cp tla2tools.jar tlc2.TLC -deadlock -config fixed.cfg OldDiskBack.tla

- `as-is`: finds the bug in 11 states. Same order as the table above.
- `fixed`: 105069 states, no error.

The first version of the model blamed a half-copied C that comes back. The real code is safe there:
the disk's own label says "half copied". The model now has that rule too.

## Run it

    cd vm
    ./make_image.sh
    KERNEL=/path/to/bzImage ./run.sh test_restart.sh
    KERNEL=/path/to/bzImage ./run.sh test_idle.sh
    KERNEL=/path/to/bzImage ./run.sh test_lockless.sh lockless

A small virtual machine with three new 128 MiB disk files. About 25 seconds for the first one.
Ubuntu's kernel has raid1 as a module: set `RAID1_KO=/path/to/raid1.ko` for `make_image.sh`.

## Checked, and not checked

- Checked: code read on f69035c81d7. Test runs on RAID 1, 5, 6 and 10, with a control beside the RAID 1 runs.
- Searched: the web and two mail archives, for events_cleared, re-add and old data.
  lore.kernel.org refused access, so the full RAID mailing list was not searched.
- Near neighbour, fixed in August 2026: 47f1441b281d, RAID 10 wiped marks while another disk was
  still missing. Different cause (a flag turned upside down), same harm.
