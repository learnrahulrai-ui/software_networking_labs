# Worksheet: LVM RAID that changes shape

No answers here. Read `raid_ctr()`, `raid_preresume()`, `raid_resume()` and `raid_postsuspend()` in `drivers/md/dm-raid.c` first, twice.

## The set-up

- Device mapper has two slots per volume: one table is live, one can be loaded and wait.
- A command loads a table, suspends the volume, and resumes it. On resume the waiting table becomes the live one.
- A RAID volume is changing its shape all the while.

## Phrases to stop at

| Phrase | Where | Ask |
|---|---|---|
| "All in-core metadata now as of current superblocks" | `raid_ctr()` | current when? |
| "Keep array frozen until resume" | `raid_ctr()` | which array is frozen here, and which is not? |
| "skip setup rs" | `raid_ctr()`, reshaping case | what is taken over without a question? |
| `RT_FLAG_RS_PRERESUMED` | `raid_preresume()` | what is done once, at the first resume? What is not? |
| `reshape_position` | `md.c`, `raid5.c`, `dm-raid.c` | how many copies of this number exist? |

## Lines of attack to try

1. Draw a time line with both slots. Mark who writes to the disks in each part.
2. List every value the waiting table read from disk. Which can change before it goes live?
3. Which of those are harmless if they are old? Why?
4. Which LVM commands load a table? Which refuse while the shape changes?
5. What happens if the move ends between load and resume?
6. Do the same for other targets that read a state when the table is loaded.

## Fill in, one row per step

| Step | Position in old table | Position in new table | Position on disk | Block 10 is really at | Block 10 is looked up at |
|---|---|---|---|---|---|
| move started | | | | | |
| new table loaded | | | | | |
| old table moves on | | | | | |
| program writes block 10 | | | | | |
| old suspended, new resumed | | | | | |
| program reads block 10 | | | | | |
| move reaches block 10 again | | | | | |

## Then answer

- Why is quiet data safe for a while, and until when?
- Why does `fsck` find nothing?
- Name two places where one line would close the gap.
