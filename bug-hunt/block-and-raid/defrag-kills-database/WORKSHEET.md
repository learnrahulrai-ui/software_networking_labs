# Worksheet: defragment and direct writes

No answers here. Read `defrag_prepare_one_folio()` in `fs/btrfs/defrag.c`, `iomap_dio_complete()` in `fs/iomap/direct-io.c` and
`dio_warn_stale_pagecache()` in `mm/filemap.c` first, twice.

## The set-up

- One file, no copy-on-write, used by a database with direct writes that do not wait (async).
- A second program tidies the same file. It goes through the page cache.
- The disk never fails.

## Phrases to stop at

| Phrase | Where | Ask |
|---|---|---|
| "Wait for any existing ordered extent" | `defrag.c` | what is over when it is gone, and what is not? |
| "Now the page range has no ordered extent any more" | `defrag.c` | so what may the code do now? |
| "Possible data corruption due to collision" | `filemap.c` | how does it know that? What does it really see? |
| `errseq_set()` | `filemap.c` | who reads it, when, and how often? |
| `inode_dio_wait()` | `inode.c` | who calls it, who does not? |
| `btrfs_inode_unlock()` | `direct-io.c` | is an async write over at that point? |

## Lines of attack to try

1. List every step of one async direct write, from the call to the last line. Mark which lock is held at each step.
2. Mark on the same list when each "is it over?" sign changes.
3. List all code in btrfs that marks a page as changed without a user write. What does each wait for?
4. Look at the newest fix in `btrfs_truncate_block()`. Which of your list does it cover?
5. Follow the error from where it is set to the program that sees it.

## Fill in, one row per step

| Step | Extent record | Direct write counter | Page in cache | Error mark on the file | Database |
|---|---|---|---|---|---|
| before | | | | | |
| direct write sent | | | | | |
| data is on the disk | | | | | |
| defragment takes the page | | | | | |
| last step of the direct write | | | | | |
| next fsync | | | | | |

## Then answer

- Is any data wrong at the end? How would you prove it?
- Why does a file with copy-on-write not show this today?
- What does a database do when fsync says "I/O error", and why?
