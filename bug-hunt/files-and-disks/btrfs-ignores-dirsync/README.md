# btrfs accepts "save every name change at once" and does nothing

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026), 6.18.44, and Ubuntu's 6.8.0-163.
Checked for earlier reports: three web searches, the btrfs manual, one mail, one forum thread. A user of the openSUSE forum wrote in 2019
that only an explicit `fsync()` gives a synchronous write on btrfs. Nobody names the missing part.
The same question was asked of ext2, jfs and reiserfs on the kernel list in 2005, and f2fs learned the option in 2014. lore.kernel.org
refused access. Not sent.

**Harm:** the user asks for it with a mount option, the system shows the option as active, and a confirmed rename, delete, new file or
new folder of the last 30 seconds is still gone after a power cut.

**Class:** no owner (3 of 5). The upper layer hands the wish down and forgets it. The file system never picks it up.

**Setup:** btrfs, mounted with `-o dirsync` or `-o sync`, or a folder with `chattr +D` or `chattr +S`.

## The two beliefs

| Where | It believes |
|---|---|
| Linux, `fs/fs_context.c` and `fs/namespace.c` | The options `sync` and `dirsync` are stored as flags for every file system. The file system acts on them |
| btrfs | Stores the flag, shows it in `/proc/mounts` and `lsattr`. **No line of `fs/btrfs/` ever asks `IS_DIRSYNC()`**, in no version I looked at (2.6.32, 3.10, 4.18, 5.15, 6.8, newest) |

What the manuals say:

- btrfs(5), attribute `D`: "synchronous directory updates, for more details search open(2) for O_SYNC and O_DSYNC".
  For another attribute (`d`) the same page says "no other special handling is done". For `D` it does not.
- mount(8), `dirsync`: "All directory updates within the filesystem should be done synchronously." It names creat, link, unlink, mkdir,
  rename and others.
- **Against this find:** the same page says further down "Some Linux filesystems don't support -o sync and -o dirsync" and names ext2,
  ext3, ext4, fat and vfat as those that do. So a maintainer can say "documented". The btrfs manual itself does not say so, and
  nothing tells the user at mount time.

ext4, XFS and f2fs ask for the flag in each of these calls and save before they return.

## Steps

`mount -o dirsync`. `f` holds "OLD", `t` holds "NEW".

| Step | Who | `f` in memory | `f` on the disk | Program was told |
|---|---|---|---|---|
| 1 | `rename(t, f)`: btrfs changes the folder in memory | **NEW** | OLD | |
| 2 | ext4 would save here. btrfs has no such line | NEW | **OLD** (should be NEW) | |
| 3 | the call returns | NEW | OLD | "done", and with `dirsync` this means "on the disk": **false** |
| 4 | power cut, up to 30 seconds later | | OLD | |
| 5 | restart | OLD | OLD | |

**The hard step is 2:** a missing line can't be seen. I found it by asking for each file system: who reads this flag?

## Result

Each try: one call, nothing else, the disk as it is at that instant, mount, look.

| Setting | btrfs | btrfs with the trial fix | ext4 | XFS | f2fs |
|---|---|---|---|---|---|
| `-o dirsync` | gone **40 of 40** | 0 of 20 | 0 of 20 | 0 of 20 | 0 of 20 |
| `-o sync` | gone **40 of 40** | 0 of 20 | 0 of 20 | 0 of 20 | 0 of 20 |
| `chattr +D` on the folder | gone **40 of 40** | 0 of 20 | 0 of 20 | not offered | 0 of 20 |
| `chattr +S` on the folder | gone **40 of 40** | 0 of 20 | 0 of 20 | gone 20 of 20 | 0 of 20 |

20 tries are 5 each of rename, new folder, delete, new empty file. btrfs ran twice.
XFS stores `+S` for a folder too and does not act on it. Its manual says less about it, so I count it only as a note.
Written **data** with `-o sync` is saved on btrfs. Only the names are not.

6.18.44: btrfs gone 80 of 80, ext4 0 of 20. Ubuntu 6.8.0-163, reset in one instant: 5 renames, 5 deletes, 5 new folders, all 15 gone.
The same on ext4: none gone.

## Who meets it

Few people use these options. Those who do have a reason: mail spools, small devices without a clean shutdown, removable disks.
They asked for exactly the thing that does not happen.

    longest wait for btrfs's own save            = 30 seconds
    average age of the newest unsaved change     = 15 seconds
    a mail spool with 1 rename a minute          = 15 / 60 = 1 in 4 power cuts loses a confirmed one

For everybody without these options nothing is wrong here: then a rename promises nothing until `fsync` of the folder.

## Model

`model/AskedForSync.tla`: two renames, the flag, btrfs's own save, a power cut at any moment.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 5 | "done", but not on the disk, 3 steps |
| `fixed.cfg` | 9 | fine |

## Trial fix

`fix-sketch.diff`: after each of the six calls, ask for the flag and save. 0 of 80 lost. It saves the whole disk state each time, which is
right but slow. A real patch would use the small log that `fsync()` uses. A sketch, not a patch.
The other honest way: refuse the option, or say in the manual that it does nothing.

## Run it

Needs root, python3, `mkfs.btrfs`. A scratch disk file in `/tmp/cut`.

    sudo python3 power_cut.py btrfs dirsync 5
    sudo python3 power_cut.py btrfs +D 5
    sudo python3 power_cut.py ext4 dirsync 5

## Your turn (no answers here)

1. With `-o sync`, a program writes 10 bytes into a **new** file on btrfs and does nothing else. Is the name safe? Why?
2. Which of your programs would notice if this option were refused instead of ignored?
3. `git grep IS_DIRSYNC fs/` in a kernel tree. Which other file systems never ask?
