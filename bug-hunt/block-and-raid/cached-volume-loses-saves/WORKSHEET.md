# Worksheet: cached volume

No answers here. Read `drivers/md/dm-cache-target.c` first, twice.

## The set-up

- Fast disk F, slow disk S, list L (which block lives where). L is on F.
- S has volatile memory. S says "done" when data is in memory.
- One block B of 64 KB. The user wrote version 1, then version 2, then `fsync`.

## Phrases to stop at

| Phrase | Where | Ask |
|---|---|---|
| "writeback" | worker that copies changed blocks back | done for whom? |
| `clear_dirty` | after that copy | what does "not dirty" promise the next reader? |
| "It would be nice if we only had to commit when a REQ_FLUSH comes through" | `commit()` caller | what is made safe by this commit, and what is not? |
| `POLICY_DEMOTE` | `mg_update_metadata()` | which copy stops being reachable here? |
| "origin device" in `process_flush_bio()` | path of a user's `fsync` | when does this path run, and when not? |

## Lines of attack to try

1. List every place where S is told to save its memory. Who calls it?
2. List every place where L is saved. Is S saved before it?
3. What if nobody writes any more, and the user only reads?
4. What if the user never calls `fsync` again?
5. Compare the same moment in `dm-thin.c`, `dm-clone-target.c`, `dm-snap.c`.
6. Does write-through mode have the same moment?

## Fill in, one row per step

| Step | F holds B at | S media holds | S memory holds | L in memory says | L on disk says | dirty? |
|---|---|---|---|---|---|---|
| `fsync` returns | | | | | | |
| idle for 6 s | | | | | | |
| other area gets busy | | | | | | |
| L is saved | | | | | | |
| F's place is used for another block | | | | | | |
| power cut now | | | | | | |
| next start, read B | | | | | | |

## Then answer

- Which row is the first where a power cut loses version 2?
- Which single value, if different, would make every row safe?
- How would you prove it on a machine without a slow disk?
