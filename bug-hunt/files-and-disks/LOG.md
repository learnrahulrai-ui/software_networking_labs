# Log: files and disks

Source read: Linux f69035c81d7, Dec 29, 2026. Times are UTC, Dec 30, 2026.
Test machines: this container (6.18.44) and a small virtual machine with the newest kernel.

## Finds per class (limit 5 each)

| Class | Count | Finds |
|---|---|---|
| Stale decision | 5, closed | RAID: an old disk comes back and is believed. ext4: a save right after defragmenting is lost. Containers on ext4: the first save to an image file is lost. Containers on btrfs: a file nobody wrote to is empty. SMB client: a small write zeroes the other machine's new text (in place of `btrfs-frozen-replace/`) |
| No owner | 5, closed | btrfs folder shared over NFS: client, NFS server and btrfs each believe that another one saves. SMB client: the folder save is not passed on. SMB client: old pages are marked as old and nobody throws them away (in place of `btrfs-ignores-dirsync/`). FAT32: after a rename nobody fills in the new line, and a new folder's first block is on the wrong list (counted as 2) |
| Deadlock | 1 | ext4 with quotas and a backup freeze. Page held back, see below |
| Lost wake-up | 1 | UDP: one thread sleeps while a packet waits. Weak harm |
| Memory ordering | 0 here | closed. The virtio_net lead is in `virtual-networking/` |
| Two owners | 2 | SMB client: the lock is handed over before the old holder's data is on the server. NFS server: client and server each leave a file's date to the other |
| Starvation, unfairness, broken packet order, two controllers fighting, broken backpressure, priority inversion, batch stall | 0 | |

## Survivors

| Folder | Harm | State |
|---|---|---|
| `raid-old-disk-returns/` | Mirror holds old data, says all good | Proven on f69035c81d7 and Ubuntu 6.8.0-163. No report found |
| `ext4-defrag-loses-saves/` | A confirmed save is gone after a power cut. PostgreSQL lost confirmed orders in 6 of 6 | Proven on f69035c81d7, 6.18.44 and Ubuntu 6.8.0-163. Trial fix works. No report found |
| `container-first-save-lost/` | In a container, a confirmed save to a file from the image is gone after a power cut | Proven on f69035c81d7, 6.18.44 and Ubuntu 6.8.0-163. Trial fix works. No report found |
| `container-empty-file-btrfs/` | In a container, a file from the image has 0 bytes after a power cut. A `chmod` is enough. An SQLite database of 520192 bytes went to 0 | Proven on f69035c81d7, 6.18.44 and Ubuntu 6.8.0-163. Trial fix works. No report found |
| `nfs-on-btrfs-nobody-saves/` | Over NFS from a btrfs or f2fs server, confirmed renames, deletes and new folders of the last seconds are gone after the server loses power | Proven on f69035c81d7, and once on Ubuntu 6.8.0-163. Trial fix works. No report found |
| `fat-rename-empties-file/` | FAT32: a renamed file has 0 bytes after a power cut, the old name is gone. Worst when the program saves the folder, but also without | Proven on f69035c81d7 and Ubuntu 6.8.0-163. Trial fix works. The mechanism was first described, as a hypothesis, in systemd issue 45507 (Dec 18, 2026). No kernel report found |
| `smb-rename-brings-old-text/` | SMB share: a file is edited and renamed. The other machine opens the new name and gets the old text, or zero bytes for the new lines of a rotated log. `sed -i` there erases the edit | Proven on f69035c81d7 with Samba and ksmbd, and on Ubuntu 6.8.0-163, 6.17.0-42, 7.0.0-56. Trial fix works. Same cause repaired in 2021 for SMB 1 only |
| `smb-zeros-over-other-machine/` | SMB share: a small write by one machine turns up to 4 KB of the other's new text into zeros | Proven on f69035c81d7 with Samba and ksmbd, and on Ubuntu 6.11, 6.14, 6.17 and 7.0. Never on 6.8. Trial fix works. No report found |
| `smb-lock-reads-old-file/` | SMB share with file locks: the next holder can read the old file, one change is lost | Proven on f69035c81d7, and on Ubuntu 6.8.0-163 with a slow server. Trial fix works. No report found |
| `virtualbox-restored-file-ignored/` | VirtualBox shared folder, the kernel's own driver: the host puts an older version of a file back with its own date, the Linux guest keeps reading the newer one, and saves it back over the restored one | Proven with the real driver of f69035c81d7 and a stand-in for the host. **Not tested with VirtualBox.** The line is from 2020. Trial fix works. No report of this cause found |
| `vm-share-guest-undoes-host/` | Folder shared with a virtual machine over 9p, `cache=mmap`: while a guest program holds a file open, a line from the guest overwrites the lines that the host just added, and an edit from the guest brings the host's old text back | Proven on f69035c81d7 and Ubuntu 6.8, 6.17, 7.0. Linux 6.3 is right with the same option. Trial fix works. No report of lost text found, the developers know that changes of the host can be missed |
| `nfs-log-keeps-old-date/` | NFS 4.2: a log that one client is writing keeps last week's date for the server and all other clients. A clean-up by date deletes it, a tar with a list leaves it out | Proven on f69035c81d7 and, for programs on the server, on Ubuntu 7.0.0-56. Ubuntu 6.8 and 6.17 are right. Trial fix works. **Half of it is known:** the developers' own test shows it since Oct 29, a repair was posted on Dec 16 to 18 |
| `smb-folder-save-is-empty/` | A Linux client of an SMB share is told "saved" for a rename or delete that is only in the server's memory | Proven on f69035c81d7 with Samba and ksmbd, and with Ubuntu 6.8.0-163 as the client of a second machine. Trial fix works. **A Samba developer objected in 2018**, the change went in anyway |
| `btrfs-ignores-dirsync/` | `-o dirsync`, `-o sync` and `chattr +D` are accepted and do nothing for names | Proven on f69035c81d7, 6.18.44 and Ubuntu 6.8.0-163. Trial fix works. Weak point: mount(8) warns that some file systems don't support it |
| `btrfs-frozen-replace/` | Read-only until mounted again. No data lost | Proven on f69035c81d7 and 6.18.44. Rare |
| `udp-two-readers/` | One reader sleeps with a packet waiting | Reproduced on 6.18.44. Usually heals |
| `btrfs-replace-fstrim/` | 7 of 7 files lost | Known, fixed by d263246fbde. Worked example |

## Still open (steps for each in `OPEN-LEADS.md`)

| Lead | Phrase | Where it stands |
|---|---|---|
| Lockless RAID bitmap, slow disk that then fails | "if (degraded) return;" at the top of the cleaner | Looks once, then waits up to 30 s. Found by the model. First test run missed the window: the array was idle and the write never started |
| ext4 `buffered_iomap`: synced direct write after the file was grown | "observable only to callers that read i_disksize directly" (Oct 9, 2026) | The write returns before the new size is on disk if one other block is slower. First run: data kept. Needs a slow block to show. The mount option is off by default |
| vhost_net busy poll | `vhost_enable_notify()` result not used | Guest refills its buffers, the kick is lost, receive waits for the next send. Needs busy poll on and an old ring format |
| Shared disk tags, two disks | "wake one waiter per freed tag" | The woken waiter is over its share and sleeps again. The wake is not passed on. Heals by itself |

## Held back

| What | Why |
|---|---|
| ext4 with quotas: after a backup freeze the disk can stay frozen for good | Proven on f69035c81d7, modelled, no report found. Its test hangs a machine, so it is not published here |

## Real, but on the ban list (recovery path), so not counted

| Place | What was seen |
|---|---|
| NFS server on ext4, XFS and btrfs: clearing part of a 4096 byte block | `fallocate` punch of 500 bytes, `fsync`, power cut on the server: the old bytes are back, 5 of 5. The server saves the inode, not the block it cleared. Whole blocks are fine. Found by random calls, 13 to 17 power cuts were enough |
| UDF: new folder, `fsync` of the folder above | The new folder is gone after a power cut, 4 of 4. Rare format, not looked into |
| ext4 with `-O fast_commit` (not the default) | One deleted file still open, one `fsync` of another file, power cut: the disk does not mount, not even read-only. `e2fsck -p` repairs it and the saved text is there. 6.18.44 and f69035c81d7. Without `fast_commit`: fine |
| f2fs, power cut during a direct write that makes a file longer: end of a file | The old size is back, but the new blocks stay behind the end. A later write further on makes them visible where zeros should be. Same tester seed, 2 of 3 runs |
| f2fs, power cut after `fsync` of a file with a hole punched into it: recovery | Once: the file came back longer than it was saved (3358720 instead of 2035712 bytes). Not looked into |
| ext4 with `buffered_iomap` (new, off by default): end of a file | Old bytes past the end of a file appear inside it when a direct write makes the file longer. Seen live, 3 of 6. Needs a power cut during an earlier shortening |

## Promises in comments (target 10 read, now 19)

The question for each: what would make this sentence a lie?

| Place | Sentence, shortened | Result |
|---|---|---|
| `btrfs_unfreeze()`, Sep 2022 | "since the fs is frozen, no one can modify the fs yet" | **False.** `btrfs-frozen-replace/` |
| `ext4_fc_replay_inode()` | "we just wrote the inode on disk, this SHOULD succeed" | **False** for a deleted file that is still open. See above |
| overlayfs documentation, 2026 | "fsync on a file also persists the parent directory changes" | True for `fsync()`. **False** for `fdatasync()`, `O_DSYNC` and `msync()` on ext4. `container-first-save-lost/` |
| overlayfs documentation, 2026 | "if a copy up is observed after a crash, the observed data is not zeroes" | **False** on btrfs, where the copy is a clone and its save is skipped. `container-empty-file-btrfs/` |
| `nfs_fsync_dir()`, NFS client | "All directory operations under NFS are synchronous, so fsync() is a dummy operation" | **False** when the server's disk is btrfs or f2fs. `nfs-on-btrfs-nobody-saves/` |
| `cifs_dir_fsync()`, SMB client | "Directory operations under CIFS/SMB2/SMB3 are synchronous" | **False** with Samba and ksmbd. `smb-folder-save-is-empty/` |
| commit cee8f4f6fca, SMB client, 2021 | "This only happens for SMB1 (deprecated) and when posix are used" | **False.** It happens with SMB 3.1.1 after a rename. `smb-rename-brings-old-text/` |
| btrfs manual, attribute `D` | "synchronous directory updates" | **False**, no code reads it. `btrfs-ignores-dirsync/` |
| jbd2, freed data | freed blocks are not used again before the commit | Read, holds |
| btrfs quota groups | "no one else can modify tree blocks" | Read, holds |
| btrfs tree log and super block | order of the two writes | Read, holds |
| btrfs relocation | extent size does not change | Read, holds |
| io_uring buffer groups | "nobody else can use them" | Read, holds |
| f2fs clean-up | block still belongs to the file | Read, holds |
| page cache, freeze during a fault | writer is counted | Read, holds |
| writeback, `I_WB_SWITCH` (two sentences) | inode stays with its writer | Read, holds |
| XFS exchange range | both files are quiet | Read, holds |
| XFS inode cluster buffer | buffer stays in memory | Read, holds |
| jbd2, invalidate | buffer is not in the running step | Read, holds |

"Read" means code reading only. No test kernel was needed for those.

## Random tester

One small newest kernel per run. Random writes, renames, clones, plus admin jobs, checked byte by byte.
Since 10:30 it also takes a copy of the disk at one instant (a power cut) and checks that saved data is there.

| File system | Runs on f69035c81d7 | Result |
|---|---|---|
| btrfs | 25 | clean. Two false alarms: the second disk was not scanned before the mount |
| XFS | 34 | clean. Two false alarms: summary counters are repaired at the next mount |
| f2fs | 20 | 17 clean, 2 cases at the end of a file, see the table above |
| ext4 | 54 | 1 hang (held back above), 1 disk that did not mount (`fast_commit`, above), 1 false alarm (a remount during a freeze). 5 runs with a wrong or lost block: these led to `ext4-defrag-loses-saves/`. With its trial fix: 14 more runs, no lost block |

Second round, random calls on a network share, compared with the server's disk after a power cut:

| Share | Power cuts | Result |
|---|---|---|
| NFS 4.2 on ext4 and XFS, without punching and shortening | 452 | clean |
| SMB (Samba) on ext4 and XFS, client with the folder fix | 582 | clean |
| container layers, other options (`metacopy`, `redirect_dir`, `index`) on XFS, f2fs, btrfs | 399 | clean |

On 6.18.44, btrfs with quotas, balance and snapshots stops within seconds: known, fixed by cacf3583229.

## Ruled out, with the reason

| Place | Why it is dead |
|---|---|
| md: spare taken out half way, no restart | `conf->fullsync` is still set and forces a full copy |
| md: spare fully rebuilt, then writes, default bitmap | One write on the healthy array raises `events_cleared` |
| md: half-copied disk returns | Its label says "half copied" (`MD_FEATURE_RECOVERY_OFFSET`) |
| md: B added while nothing is missing | `saved_raid_disk` is wiped once the array is whole |
| ext4 writeback pieces merged at the end | `io_private` is compared before a merge, so the size flag survives |
| Packet scheduler, lockless run bit | Both sides look again after setting the bit |
| veth stop and wake, tun stop and wake | Each side looks again after changing the flag |
| Async I/O, "wait for N events" | The count is worked out again after every wake |
| Pipe readers and writers | Each one woken wakes the next |
| Journal wait for a full transaction | Everyone is woken, not one |
| Buffer lock with mixed waiters | Only a longer wait, no loss |
| NVMe, two paths to one disk: a request finds no path and is parked just after the wake-up | Real gap since 2019 (504db087aacc closed it in one of the places). The scan after each reconnect wakes the list again, so it heals. Also a reset path |
| f2fs swap file that is moved while in use | The clean-up may unpin a file after 2048 failed tries, and the swap code would not know. But the last piece stays in the open segment, so the clean-up never picks it. 6 runs at 92 to 99 % full: 0 tries |
| btrfs direct write over several old pieces (540d40cd02e, Dec 14, 2026) | Checks for preallocated pieces first, and holds the lock |
| btrfs map of the new disk: scrub, balance, resize | They can't run beside a replace |

## Pushed

| Time | What |
|---|---|
| 09:19 | Homework for the veth page |
| 10:01 | This folder |
| 10:04 | `OPEN-LEADS.md`, and `virtual-networking/virtio-stuck-receiver/` from another hunt |
| 14:58 | RAID on every level, `btrfs-frozen-replace/`, promises, tester results. 11:00 to 14:00 were missed: the hunt was paused |
| 15:23 | `ext4-defrag-loses-saves/` |
| 15:34 | `container-first-save-lost/` |
| 15:47 | `container-empty-file-btrfs/` |
| 20:00 | `nfs-on-btrfs-nobody-saves/`, end of this hunt. 16:00 to 19:00 were missed: the hunt was paused from 16:02 to 19:54 |
| Dec 31, 04:56 | Second round, until 11:35. `smb-folder-save-is-empty/`, `btrfs-ignores-dirsync/` |
| Dec 31, 05:28 | `fat-rename-empties-file/` |
| Dec 31, 05:40 | Correction of the FAT page: credit to the systemd report, "proves it" taken back, the 2019 mail thread added |
| Dec 31, 05:50 | FAT page: a change from Dec 11 (files without a name) has the same gap, 20 of 20 finished saves lost, 0 of 20 with the trial fix. Today's systemd is safe there. Random tests: renames, links and folder saves on ext4, XFS, btrfs, f2fs, exFAT, NTFS, about 1,100 power cuts, 0 wrong; two NFS clients and the server on the same files, 15,358 calls, 0 wrong |
| Dec 31, 06:25 | `smb-lock-reads-old-file/` (new, two owners, 1 of 5). Dropped on the way: two NFS clients with the same host name share one lock (documented, my test's mistake); a full NFS disk (the program is told, 6 of 6 ways); programs stuck forever on a Samba lock (they wait 5 to 12 s, then go on). File locks over NFS between two machines and the server: 19,784 calls, 0 wrong |
| Dec 31, 07:00 | `smb-zeros-over-other-machine/` (new, the best of this round, stale decision). It takes the place of `btrfs-frozen-replace/` among the five of its class. Also seen, real but rare, no page: btrfs, a saved file gets a second name in another folder, the first name is deleted, only the **old** folder is saved, power cut: the file is gone, 4 of 4 (ext4, XFS, f2fs 0 of 4). 6,700 random power cuts on names and folders in all, that was the only loss |
| Dec 31, 07:36 | `smb-rename-brings-old-text/` (new, no owner). It takes the place of `btrfs-ignores-dirsync/` among the five of its class. `smb-zeros-over-other-machine/`: ksmbd 60 of 60, Ubuntu 6.14 and 6.17 added. Seen, no page: Samba, `mv` within a second after another machine read the file fails with an error (visible, harmless). ext4 with `-O fast_commit`, not the default: after 3 of 18 power cuts the disk does not mount before `fsck`, all three with a file that was made without a name and then linked |
| Dec 31, 08:30 | `nfs-log-keeps-old-date/` (new, two owners, 2 of 5). Known, no page: `cp -p`, `mv` from another disk and `tar x` onto NFS 4.2 lose the file's old date (repair posted in September 2026, not in this tree). Seen, no page: GNU tar on an NFS server fails with "Resource temporarily unavailable" for a file that a client holds, the second try works. My earlier NFS tests used a short cut that exists only when client and server are one machine (`localio`). Repeated without it: two clients, 16,948 calls, 0 wrong. Programs that write files inside a memory limit of 24 to 100 MB on ext4 and XFS: 82 of 84 runs fine, 2 killed, both with a limit of 24 MB of which the program itself used 60 %; folder lists of two SMB clients, 4,945 calls, 0 wrong; dates of changed files on SMB |
| Dec 31, 09:16 | Correction of `nfs-log-keeps-old-date/`: I wrote "no report found", that was wrong. The developers' test suite shows half of it since October and a repair was posted two weeks ago. Added: a file that is touched as a sign of life looks dead to the other computer (Ubuntu 6.17 and 7.0). Debian's lock program is safe, 0 of 12 locks lost. Dropped on the way: "NFS client waits forever after a server start" (my test machine had too little memory). Clean: a full disk or a full quota gives deleted space back to the next writer at once (ext4, XFS, btrfs, f2fs, quotas on three of them: 0 of 203 refused); the new folder listing of Dec 11 (ext4, XFS, btrfs, tmpfs, f2fs, exFAT, 4 container setups: about 11,000 lists while other programs add, delete and rename, 0 wrong) |
| Dec 31, 09:36 | `vm-share-guest-undoes-host/` (new, two owners, 3 of 5) |
| Dec 31, 09:50 | `virtualbox-restored-file-ignored/` (new, two owners, 4 of 5). Clean: virtiofs with its normal settings (10 of 10 cases right on Ubuntu 7.0). With virtiofsd's `--writeback`, which nobody gets without asking for it, a guest's line overwrites the host's as on 9p. Clean: an older version put back on Samba, ksmbd and NFS, 36 of 36 |
