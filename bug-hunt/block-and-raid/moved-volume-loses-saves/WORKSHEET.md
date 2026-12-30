# Worksheet: moved volume

No answers here. Read `submit_bio_noacct()` in `block/blk-core.c` and `dm_set_device_limits()` / `dm_table_set_restrictions()` in `drivers/md/dm-table.c` first, twice.

## The set-up

- Disk A has no volatile memory. Disk B has one.
- Volume V sits on A. An encrypted device C sits on V. A file system sits on C.
- The user runs `pvmove` from A to B while everything stays mounted.

## Phrases to stop at

| Phrase | Where | Ask |
|---|---|---|
| "Filter flush bio's early so that bio based drivers without flush support don't have to worry" | `submit_bio_noacct()` | who knows the answer, and since when? |
| `bdev_write_cache(bdev)` | same place | which device's flag is this, C, V or the disk? |
| "blk_stack_limits" | table load | how often does this run in the life of C? |
| "write through" | `/sys/block/dm-*/queue/write_cache` | read it on C, V, A, B before and after |

## Lines of attack to try

1. For each flag, write down who sets it and at which moment.
2. What can change below C without C taking part?
3. What does a dropped sync return to the caller?
4. Try the move in the other direction. Is it still a problem?
5. Which other commands swap the table under a mounted volume?
6. Which other limits are copied the same way?

## Fill in, one row per step

| Step | Flag on C | Flag on V | Disk in use | Sync reaches the disk? | Data on media |
|---|---|---|---|---|---|
| start | | | A | | |
| file 1 written, synced | | | A | | |
| `pvmove` done | | | B | | |
| file 2 written, synced | | | B | | |
| power cut | | | B | | |
| read files 1 and 2 | | | B | | |

## Then answer

- Which two cells in one row can not both be right?
- What did the user do wrong?
- Name one more pair of layers with the same pattern.
