# btrfs folder shared over NFS: confirmed renames and deletes are gone after the server loses power

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026). Ubuntu's 6.8.0-163: one reset, all 4 changes gone.
No earlier report found (four web searches, one mail thread of July 2026 about this kind of save, which does not name btrfs;
lore.kernel.org refused access). Not sent.

**Harm:** a program on machine A saves the careful way and is told "saved". Machine B, the server, loses power.
After the restart the old file is back. Machine A never stopped and still believes "saved".

**Class:** no owner (1 of 5). Three layers, each sure that another one does the save.

**Setup:** a btrfs folder shared by the Linux NFS server with the safe option `sync`. f2fs has the same hole. ext4 and XFS don't.

## The three beliefs

| Layer | Where | It believes |
|---|---|---|
| NFS client | `nfs_fsync_dir()`, `fs/nfs/dir.c` | "All directory operations under NFS are synchronous, so fsync() is a dummy operation." The **server** saves |
| NFS server | `commit_metadata()`, `fs/nfsd/vfs.c`, Feb 2010 (f501912a35c0) | I ask the file system. If it has no hook of its own, `sync_inode_metadata()` does it. The **file system** saves |
| btrfs | hook removed in Jul 2018 (3c4276936f6f): "btrfs_write_inode() is actually unnecessary" | Who wants a folder saved calls `fsync()` on it. The **caller** saves |

Each is right alone. Put together, nobody saves, and "saved" is sent anyway.

ext4 had the same hole. It was closed in Dec 2018 (fde872682e17), for ext4 only. Its message says that the general way
"doesn't work on all file systems". XFS has had its own hook since 2010.

## Steps

`f` on the share holds "old text". Machine A wants "NEW TEXT" in it.

| Step | Who | Name `f` in the server's memory | Name `f` on the server's disk | A was told |
|---|---|---|---|---|
| 1 | A writes `f~`, `fsync(f~)`. The server saves the data | old text | old text | `f~` saved, true |
| 2 | A renames `f~` to `f` | **NEW TEXT** | old text | |
| 3 | server asks btrfs to save the folder. btrfs has no hook: nothing happens | NEW TEXT | **old text** (should be NEW TEXT) | "renamed" |
| 4 | A calls `fsync(folder)`. The client sends **nothing** | NEW TEXT | old text | **"saved", false** |
| 5 | server's power fails, up to 30 seconds later | | old text | |
| 6 | server is back. A reads `f` | old text | old text | |

**The hard step is 3:** no error, no message, no log line. The hook is simply not there.

## Result

Each try: one change by the client, one save of the folder, the server's disk as it is at that instant, mount, read.

| Client does, then saves the folder | btrfs | f2fs | ext4 | XFS | btrfs, no NFS | btrfs with the trial fix |
|---|---|---|---|---|---|---|
| careful save of a file | gone **10 of 10** | 5 of 5 | 0 of 5 | 0 of 5 | 0 of 8 | 0 of 10 |
| mail delivery, `tmp/` to `new/` | gone **10 of 10** | 5 of 5 | 0 of 5 | 0 of 5 | 0 of 8 | 0 of 10 |
| rename | gone **10 of 10** | 5 of 5 | 0 of 5 | 0 of 5 | 0 of 8 | 0 of 10 |
| new folder | gone **10 of 10** | 5 of 5 | 0 of 5 | 0 of 5 | 0 of 8 | 0 of 10 |
| delete a file | gone **10 of 10** | 5 of 5 | 0 of 5 | 0 of 5 | 0 of 8 | 0 of 10 |
| second name for a file | gone **10 of 10** | 5 of 5 | 0 of 5 | 0 of 5 | 0 of 8 | 0 of 10 |
| `chmod`, `fsync` of the file | gone **10 of 10** | 5 of 5 | 0 of 5 | 0 of 5 | 0 of 8 | 0 of 10 |
| new file, `fsync` | 0 of 10 | 0 of 5 | 0 of 5 | 0 of 5 | 0 of 8 | 0 of 10 |
| SQLite commit, `synchronous=EXTRA` | gone **13 of 13** | | 0 of 8 | | 0 of 13 | 0 of 5 |

The last line but one matters: a **new file** that is saved is safe. What is lost is every change to **names**, and `chmod`.
SQLite commits by deleting its journal file. The delete is lost, so after the restart SQLite undoes the commit.

Ubuntu 6.8.0-163, a virtual machine with the normal NFS server, reset in one instant after four changes:

    btrfs   a=OLD, files: a a~ b c
    ext4    a=NEW, files: a b2 newfolder

## Who meets it

People who share a btrfs folder over NFS: home and office file servers, mostly. Not machines on ext4 or XFS.
Makers of ready-made storage boxes use their own kernels. **Not tested here**, so no claim about them.

There is no special moment to hit. The newest changes, up to 30 seconds of them, are at risk all the time.

    30 seconds between btrfs's own saves         = 15 seconds unsaved on average
    1 mail or careful save a minute              = 15 / 60 = 1 in 4 crashes loses one
    1 power cut or crash of the server a year    = 1 lost save in 4 years, for each such server

A busier share loses more: 10 changes a second x 15 seconds = 150 changes, each one confirmed.
A server with a battery and few crashes will rarely see it.

## Model

`model/NobodySaves.tla`: one rename, the server's request, the client's folder save, btrfs's own save, a power cut at any moment.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 5 | "saved", but the old name is on the disk, 4 steps |
| `fixed.cfg` | 5 | fine |

## Trial fix

`fix-sketch.diff`: give btrfs the hook that ext4 and XFS have. This one saves the whole disk state each time. It is right but slow.
A real patch would save only the folder, like `fsync()` does. A sketch, not a patch.

Without a fix, two ways around it for a share that must not lose anything: ext4 or XFS below it, or a save on the server itself.

## Not checked

- Kernels before 6.8. The old hook of before 2018 may or may not have been reached from here.
- NFS version 3. The server uses the same function, so I expect the same.
- The text of the NFS standard: the site refused access. The rule is taken from the client's own comment.

## Run it

Use a throwaway virtual machine: `server.sh` hides `/var/lib/nfs`. Needs root, python3, dmsetup, `nfs-kernel-server`, `mkfs.btrfs`.

    sudo python3 power_cut.py btrfs 5 nfs save,rename,delete,new,sqlite
    sudo python3 power_cut.py ext4 5 nfs save,rename,delete,new,sqlite
    sudo python3 power_cut.py btrfs 5 local save,rename,delete,new,sqlite

## Your turn (no answers here)

1. Which of the three layers can be fixed alone so that the table is right again? Try each one.
2. A renames `x` to `y`, then writes and saves `y`. Is the new name safe now? Fill in a new row, then look at the "new file" line.
3. The server gets the rename, saves it, and loses power before it answers. What does A see, and is that a bug?
