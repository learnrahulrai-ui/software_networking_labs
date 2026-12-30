# Broken promises

A comment in the code promises something. I write down what would make it false, turn it into a warning in my test kernel, and run
ordinary work. Source: Linux f69035c81d7. "Fired" means the promise was false at least once.

| # | File and line | Promise, short | What would make it false | Fired? | Harm |
|---|---|---|---|---|---|
| 1 | `raid10.c:1067` | no flag "reshape runs" means nothing is half moved | a pause, or a restart | **yes** | wrong data, see `raid10-paused-grow-reads-wrong-place/` |
| 2 | `dm-raid.c`, `raid_ctr()` | "All in-core metadata now as of current superblocks" | the live table goes on working after the load | **yes** | wrong data, see `lvm-raid-reshape-loses-writes/` |
| 3 | `fs/super.c`, `setup_bdev_super()` | the hold-still flag read at mount stays right | RAID 5 `skip_copy` changed later | **yes** | wrong parity, see `raid5-parity-goes-wrong/` |
| 4 | `dm-cache-target.c`, `clear_dirty()` | a clean block is safe on the slow disk | the slow disk has volatile memory | **yes** | lost saves, see `cached-volume-loses-saves/` |
| 5 | `raid10.c:2354` | "the bi_io_vec layout is the same for both 'first' and 'i'" and "all vec entries are PAGE_SIZE" | two pages next to each other in memory get merged on one disk's list only | **yes**, in a plain `repair` | none. The code compares page by page and never uses that layout. The comment is out of date |
| 6 | `dm-raid1.c:1361` | "we know that all of our I/O has been pushed" | a new write comes in after the last look | **yes**, mirror suspended under load, first try | none found. Device mapper waits for those writes later |
| 7 | `raid5.c:2800` | a corrected read error "cannot happen on a replacement device" | a replacement reads again after an error | no. Read errors on the replacement and two others, 8 s of writes | |
| 8 | `blk-flush.c:112` | "biotail is guaranteed to equal the original bio" | a save request made of several parts | no. ext4 and direct writes, 4 schedulers | |
| 9 | `loop.c:1215` | "if we are the only opener", no new one comes in | an opener between the count and the mark | no. 40 rounds, 3 readers against a detach | |
| 10 | `nvme/target/tcp.c:1149` | out of commands "should never happen" | more commands than the queue is deep | no. Random multipath tests over TCP | |

6 of 10 were false. 4 of those 6 lose or damage data. The two harmless ones show why "false" alone is not a bug.

Checked with ordinary work only, on one machine. "No" means not seen, not proven.
