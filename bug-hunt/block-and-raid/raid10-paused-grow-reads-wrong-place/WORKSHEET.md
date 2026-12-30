# Worksheet: RAID 10 grow

No answers here. Read `raid10_find_phys()`, `choose_data_offset()` and `reshape_request()` in `drivers/md/raid10.c` first, twice.

## The set-up

- 4 disks, 2 copies of each block. A fifth disk is added.
- Every block gets a new place. Blocks move one after the other, lowest first.
- The user can go on reading and writing all the time.

## Phrases to stop at

| Phrase | Where | Ask |
|---|---|---|
| `reshape_progress` | `raid10.c` | what does it say when nothing is running? |
| `reshape_safe` | `raid10.c` | how does it differ from progress? |
| `MD_RECOVERY_RESHAPE` | `raid10.c`, `md.c` | who sets it, who clears it, and what does it really mean? |
| `R10BIO_Previous` | `raid10_find_phys()` | which question does it answer? |
| `new_data_offset` | `md.h` | from which moment on must it be used, for which blocks? |
| "frozen", "idle" | `sync_action` | what is still half done then? |

## Lines of attack to try

1. Make two lists: places that ask the flag, places that ask the progress.
2. In which states do the two answers differ? Write down each way to get there.
3. What does the array do between start and the first write?
4. Do the same for RAID 5. What does it ask?
5. Follow a read, a write and a trim through each state.

## Fill in, one row per step

| Step | Progress | Flag | Page 0: layout used | Page 0: offset used | Page 0 reads as | Page 9000 reads as |
|---|---|---|---|---|---|---|
| before the grow | | | | | | |
| grow has moved 37376 sectors | | | | | | |
| paused | | | | | | |
| page 0 written while paused | | | | | | |
| going on | | | | | | |
| done | | | | | | |
| other branch: restart instead of pause | | | | | | |

## Then answer

- Which damage heals by itself, and which stays?
- Why does the array not repair itself after a restart?
- What would a careful admin do that makes it worse?
