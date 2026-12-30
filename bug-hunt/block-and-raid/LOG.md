# Log: RAID, volumes, block layer, NVMe

Source read: Linux f69035c81d7, Dec 29, 2026. Times are UTC, Dec 30, 2026.
Test machine: that same kernel, started as a program on one computer. Emulated disks only. See `test-machine/`.

## Finds per class (limit 5 each)

| Class | Count | Finds |
|---|---|---|
| Stale copy of a fact | 3 | Moved volume stops passing on saves. RAID 5 parity goes wrong. LVM RAID starts its move again from an old position |
| Asking the worker, not the work | 1 | Paused RAID 10 grow reads the wrong place |
| Done taken for safe | 1 | Cached volume throws away its only safe copy |
| Right questions in the wrong order | 1 | Old disks of a mirror come back after a grow |
| A count taken for a history | 1 | Two halves of a mirror called up to date |
| Almost over taken for over | 1 | Defragment makes a database kill itself |

## Survivors

| Folder | Harm | State |
|---|---|---|
| `old-disks-come-back-after-grow/` | Mirror moved to bigger disks, old ones left plugged in: a restart brings back the old files, everything newer is gone from view | Reproduced every time when an old disk shows up first. In `mdadm`, not the kernel. No report found. Model, worksheet and trial fix done |
| `split-mirror-called-in-sync/` | Both halves of a mirror ran alone once: adding one back makes no copy. 30 of 30 new files read wrong | Reproduced every time. A relative was fixed in 2006, this case not found reported. Model, worksheet and trial fix done |
| `lvm-raid-reshape-loses-writes/` | Change the speed of a running reshape, or snapshot it: about 10% of a database file turned into pages of somebody else. No error | Reproduced. No report found. Model, worksheet and trial fix done |
| `raid10-paused-grow-reads-wrong-place/` | Pause a grow: every moved block reads wrong, writes destroy others. Restart in the middle: the file system is not found | Reproduced every time. No report found. Model, worksheet and trial fix done |
| `defrag-kills-database/` | btrfs: defragment a folder without copy-on-write, and MariaDB in it stops itself, or a disk image in it turns read-only. No data is wrong | Reproduced, 4 of 8 runs. A twin was fixed on Nov 18, 2026. No report for this one found. Model, worksheet and trial fix done |
| `raid5-parity-goes-wrong/` | About 290 of 15,872 pages that nobody touched come back wrong after one disk is lost. No crash, no power cut. 0 in the controls | Reproduced. No report of the harm found, the gap itself was named in 2023. Model and worksheet done |
| `moved-volume-loses-saves/` | 5 of 5 synced files gone after a power cut, 0 of 5 in the control | Reproduced twice. No report found. Model and worksheet done |
| `cached-volume-loses-saves/` | 128 of 256 synced blocks gone after a power cut, 0 of 256 in the control | Reproduced twice. No report found. Model and worksheet done |

The two at the bottom need a power cut at a bad moment. The RAID 5 one needs a dead disk. The RAID 10 one needs nothing but a pause or a restart.

## How many people can meet each one

No number is known for any of them, and none hits most Linux users. What can be said is what it takes.

| Find | Settings | What the user has to do | Then |
|---|---|---|---|
| Old disks come back | default | move an `mdadm` mirror to bigger disks, leave an old disk plugged in and not wiped, restart | depends on which disk shows up first |
| Two halves | default for small arrays, up to somewhere between 60 and 120 GB | start each half alone once, then `--add` the missing one | happens every time |
| Defragment | default on SUSE with MariaDB, else copy-on-write turned off by hand | defragment the folder while the database runs | 4 of 8 runs of 40 passes |
| RAID 10 grow | default. On Ubuntu also for the restart | grow an `mdadm` RAID 10, then pause it or restart before it is done | happens every time |
| LVM RAID reshape | default | add stripes to an LVM RAID 5 or 6, run a second LVM command on it before it is done, while programs write | happened in 4 of 4 tests with new stripes |
| RAID 5 parity | `skip_copy` on, off by default | 5 or more disks, switch turned on after the mount, later lose a disk | damage in every test |
| Moved volume | default | encryption on LVM, `pvmove` to a disk with a volatile cache, later a power cut | a few seconds of saves lost |
| Cached volume | writeback mode, not the default | LVM cache on a hard disk, then a power cut at a bad moment | some blocks lost |

## Leads: phrase, attack, dates

| Lead | Phrase that carries the belief | Lines of attack | New change | Old reader |
|---|---|---|---|---|
| Moved volume | "Filter flush bio's early so that bio based drivers without flush support don't have to worry" | a) who sets the flag, and when again? b) what can change below without a new table on top? | none needed, the gap is old | Sep 2010 (1e87901e189c), 16 years |
| LVM RAID reshape | "All in-core metadata now as of current superblocks" | a) current when? b) who moves on after that? c) which commands load a table? | found by a random LVM command test | dm-raid reshape, 2017, not checked to the day |
| RAID 10 grow | `!test_bit(MD_RECOVERY_RESHAPE)` means "use the old offset" | a) who clears the flag? b) what is half done then? c) what does RAID 5 ask? | found by a random command test, `idle` during a grow | RAID 10 reshape, 2012 (3ea7daa5d7fd) |
| RAID 5 parity | "Don't copy data from bio to stripe cache" | a) who may still change the page? b) is the flag asked again, or copied? c) does a wrong parity heal? | flag became a copy taken at mount, Sep 2020 | `skip_copy`, May 2014 (d592a9969141), 6 years before |
| Cached volume | "It would be nice if we only had to commit when a REQ_FLUSH comes through" | a) what does commit make safe? b) what did the copy make safe? c) what do the sister drivers do first? | sister fixes, Dec 2019 to Jan 2021 | cache rework, Mar 7, 2017 (b29d4986d0da) |

## Open

| Lead | Where it stands |
|---|---|
| SCSI multipath (new in Nov 2026, marked experimental) | The shared disk copies size and cache setting from a path only when the path is added (`sd_mpath_revalidate_head()`). A rescan updates the path, not the shared disk. Read only, not tested. Off by default |
| Write cache of a SCSI disk turned on with a raw command | The kernel asks for the cache setting only on a rescan. Until then it sends no saves. Read only. The raw command is the user's own act |
| NVMe with two paths: a handover between them now fails the disk instead of waiting | Came from the one failing random run. Tested: a file system aborts even if both paths are "inaccessible" for only 0.05 s. With the rule from before Oct 8, 2026 it waits. The change was made on purpose, so it may be called intended. Needs two storage controllers. See `nvme/LOG.md` |
| Mirror target used by `pvmove` | Same class as the cached volume: the finished copy is not saved before LVM's list points to it. Read only, not tested |
| btrfs files without checksums on a disk that needs pages to hold still | btrfs turns holding still off by itself. One short run, 0 mismatches |

## Ruled out or already known

| Place | Why |
|---|---|
| RAID 10 with the lockless bitmap: a rebuild looks up disk positions in a map of array positions and skips real data | Real by reading, but reported: "md: only consult skip_sync_blocks when 'j' is in the bitmap's domain", Jul 19, 2026. Still not in f69035c81d7 |
| bcache: written back, not saved, marked clean | Known. Patches posted 2019, 2025, 2026 |
| dm-snapshot merge | Saves before it commits, since Jan 2021 |
| dm-thin, dm-clone, dm-writecache | Save before they commit. 5 power cuts on thin, 6 on writecache, 6 on clone: no loss |
| Power cuts on 19 stacks | See the table below. No loss of a synced block |
| Mounted volume renamed, a new one takes the old name | `/proc/mounts` shows the old name, so `df` points at the wrong volume. But `lvresize -r` notices and refuses, `mkfs` hits only the free one. No wrong target found |
| RAID 5: read while a grow is paused | Waits and burns one processor, ends as soon as the grow goes on |
| dm-writecache: trim, direct write or new write while an old copy is on its way back | A block on its way back is never reused, the new write gets a new place |
| dm-cache: trimmed area marked "don't copy", then written again | Every write path clears the mark first |
| RAID 5 trim with the lockless bitmap | Rounded to whole stripes before the map is touched |
| zram: shared unpacking, slot freed before the new copy is stored (Oct and Nov 2026) | Read. A failed overwrite leaves zeros instead of old data, and the write reports the error. Allowed |
| Loop device: newest changes to sync, limits, short writes | Read. Nothing left over in the old readers |
| Block cgroup: requests without a group (Dec 2026) | All readers handle the empty value |
| Thin volumes and snapshots, LVM commands at random, trim on | 29 runs, every volume and snapshot checked: nothing |
| dm-crypt: new option sets loaded while in use. Changing the disk key while in use | 0 wrong blocks. The key change was one short run, without power cuts |
| zram: write back, recompress, compact while in use | Part of 36 runs: nothing |
| Compressed swap (zswap): new batched write back (Oct 2026) | Read. A memory group of the old kind (cgroup v1) could wait for a page that the same task has not sent yet. Not tested, old setup, dropped |
| Device mapper: new list of devices per table (Dec 2026) | Read. All readers moved over |
| dm-crypt async writes, dm-thin trim range (Nov and Dec 2026) | Read. Fixes look complete |
| Cached LVM volume: snapshot refused in my tests | LVM's own cache check fails first in the test machine. Not a kernel matter |
| RAID: a failed save command on one member is reported as success | Known to its authors, the comment says "disk data may be lost" |

NVMe has its own log in `nvme/`.

## Power cuts, 19 stacks

Random writes, reads and syncs from 8 threads. Power cut at a random moment, half of the unsaved pages kept. 6 to 14 rounds each.
Every synced block was read back after each cut.

| Stack | Synced blocks lost |
|---|---|
| Plain disk | 0 |
| RAID 1, with and without bitmap | 0 |
| RAID 5, with bitmap, without, with partial parity log | 0 |
| RAID 6, RAID 10 | 0 |
| LVM RAID 1, 5, 10 | 0 |
| Thin, snapshot, clone, writecache | 0 |
| Cache, write-through and writeback | 0. These short runs never demote, so they can not show the find above |
| Integrity, journal, bitmap and direct mode | 0 |

Two early mismatches were faults in my checker: it counted a sync that returned after the cut, and it did not learn the
state of blocks next to an unreadable one. Both fixed.

## Random command tests

Tagged blocks are written and checked while random commands run. Testers are in `test-machine/`. The trial fixes were on, so that known finds do not show again.

| Tester | Runs | Alarms | What they were |
|---|---|---|---|
| `mdfuzz.sh`, RAID 1, 5, 6, 10 | 39 | 8 | The RAID 10 find. Two harmless warnings of my own. One array that would not start: that led to the old disks find. Rest: time ran out |
| `lvfuzz.sh`, LVM volumes | 49 | 6 | Harmless warnings of my own. Two hangs after LVM gave up in the middle of a change and said so |
| `snapfuzz.sh`, thin volumes and snapshots | 29 | 0 | |
| `blkfuzz.sh`, loop, encryption, compressed disk | 36 | 4 | Three full disks. One led to the defragment find |
| `nvfuzz.sh`, NVMe with two paths | 32 | 1 | Open, see above |

## Promises in comments

10 promises turned into warnings, 6 were false, 4 of those damage data. See `BROKEN-PROMISES.md`.

## Test tool fault found on the way

null_blk with a cache writes overwrites straight to the media (`null_insert_page()`), so a power cut test with it never loses
an overwrite. Test driver only, no harm to users. It hides bugs from everyone who tests with it. My copy is patched.
