# Worksheet: a mirror in two halves

No answers here. Read `super_1_validate()` in `drivers/md/md.c` and `raid1_add_disk()` in `drivers/md/raid1.c` first, twice.

## The set-up

- Two disks, one mirror, no change map.
- Either disk can start alone when the other one is missing.
- Later both are there. One runs, the other is added by hand.

## Phrases to stop at

| Phrase | Where | Ask |
|---|---|---|
| "just a hot-add of a new device" | `md.c` | which case is meant, and which case is not mentioned? |
| `ev1 < mddev->events` | `md.c` | what do the other two outcomes mean? |
| "we don't need a full recovery if this was recently any drive of the array" | `raid1.c` | what does "recently" have to promise? |
| `saved_raid_disk` | `raid1.c` | who sets it, and what follows from it? |
| `dev_roles` | the disk's own label | what does each half write there about the other? |

## Lines of attack to try

1. Write down what a count can tell you, and what it can not.
2. Find each place that raises the count. Can two disks raise it apart from each other?
3. Compare the check at start with the check at a later add. What does one ask that the other does not?
4. Repeat with a change map. Why is the result different?
5. Read the discussion from Aug 2006. Which step of yours did it not have?

## Fill in, one row per step

| Step | Count A | Count B | A's list of members | B's list of members | Blocks that differ |
|---|---|---|---|---|---|
| healthy | | | | | |
| only B runs, writes | | | | | |
| only A runs, writes | | | | | |
| B is added | | | | | |
| copy done? | | | | | |
| a file is read four times | | | | | |

## Then answer

- What does the user see that could warn them?
- What does a check of the array do now, and which half would a repair keep?
- Would a rule "counts must be equal" be enough?
