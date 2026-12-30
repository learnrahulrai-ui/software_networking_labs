# Log: RAID, volumes, block layer, NVMe

Source read: Linux f69035c81d7, Dec 29, 2026. Times are UTC, Dec 30, 2026.
Test machine: that same kernel, started as a program on one computer. Emulated disks only. See `test-machine/`.

## Finds per class (limit 5 each)

| Class | Count | Finds |
|---|---|---|
| Stale copy of a fact | 3 | Moved volume stops passing on saves. RAID 5 parity goes wrong. LVM RAID starts its move again from an old position |
| Asking the worker, not the work | 1 | Paused RAID 10 grow reads the wrong place |
| Done taken for safe | 1 | Cached volume throws away its only safe copy |

## Survivors

| Folder | Harm | State |
|---|---|---|
| `lvm-raid-reshape-loses-writes/` | Change the speed of a running reshape, or snapshot it: about 10% of a database file turned into pages of somebody else. No error | Reproduced. No report found. Model, worksheet and trial fix done |
| `raid10-paused-grow-reads-wrong-place/` | Pause a grow: every moved block reads wrong, writes destroy others. Restart in the middle: the file system is not found | Reproduced every time. No report found. Model, worksheet and trial fix done |
| `raid5-parity-goes-wrong/` | About 290 of 15,872 pages that nobody touched come back wrong after one disk is lost. No crash, no power cut. 0 in the controls | Reproduced. No report of the harm found, the gap itself was named in 2023. Model and worksheet done |
| `moved-volume-loses-saves/` | 5 of 5 synced files gone after a power cut, 0 of 5 in the control | Reproduced twice. No report found. Model and worksheet done |
| `cached-volume-loses-saves/` | 128 of 256 synced blocks gone after a power cut, 0 of 256 in the control | Reproduced twice. No report found. Model and worksheet done |

The last two need a power cut at a bad moment. The RAID 5 one needs a dead disk. The RAID 10 one needs nothing but a pause or a restart.

## How many people can meet each one

No number is known for any of them, and none hits most Linux users. What can be said is what it takes.

| Find | Settings | What the user has to do | Then |
|---|---|---|---|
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
| Mirror target used by `pvmove` | Same class as the cached volume: the finished copy is not saved before LVM's list points to it. Read only, not tested |
| btrfs files without checksums on a disk that needs pages to hold still | btrfs turns holding still off by itself. One short run, 0 mismatches |
| 10 promises in comments | Not started. One outside the code already failed: "perfectly safe" to pause a reshape (2014), false for RAID 10 |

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

## Test tool fault found on the way

null_blk with a cache writes overwrites straight to the media (`null_insert_page()`), so a power cut test with it never loses
an overwrite. Test driver only, no harm to users. It hides bugs from everyone who tests with it. My copy is patched.
