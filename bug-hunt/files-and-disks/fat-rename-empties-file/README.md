# FAT32: rename a file, lose power, and the file has 0 bytes

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026) and Ubuntu's 6.8.0-163. The same code is in 2.6.32 (2009).

**The idea is not mine first.** systemd issue 45507, Dec 18, 2026: after a finished system update and a power cut, the new boot file on the
FAT boot partition had 0 bytes. The reporter already describes the mechanism: "the new directory entry is on disk with size 0 and
cluster 0", and the real values are written "only when the inode is next written back". They call it a hypothesis, not a confirmed
diagnosis. On Dec 23 another commenter read systemd's code: it does not `fsync` the file again after the rename.
Several small projects also wrote a workaround for themselves this year ("sync the file again after the rename on FAT").

**What this page adds:** the mechanism shown at work on two kernels, the place in the kernel, the USB stick case without any `fsync`,
a second hole, a model and a trial fix. It fits that report. It does **not** prove that this caused that failure: their test ran
on Debian 13 with systemd 257.13, and I did not run systemd.

**Earlier talk on the kernel list:** "Is rename(2) atomic on FAT?", linux-fsdevel, Oct 2019, by people who care about boot partitions.
I read three of its mails on spinics.net. They ask about the order of the writes and find no answer. None of the three names the empty file.
I found no kernel report of the empty file and no fix in the newest tree. Checked: three web searches, the systemd issue, one of the workarounds,
those three mails. lore.kernel.org refused access, so I could not read the rest of the thread. Not sent.

**Harm:** the only copy of a file is destroyed. The old name is gone, the new name is empty. Also when the program did everything right
and was told "saved".

**Class:** no owner (4 and 5 of 5, class closed). There are two holes in one place, see below.

**Setup:** nothing special. FAT32 (`vfat`): most USB sticks, memory cards, the EFI boot partition of nearly every PC, `/boot` on a Raspberry Pi.

## The two beliefs

FAT has no inodes on the disk. The **folder's line** holds the name, the size and the first block of the file, side by side.

| Who | It believes |
|---|---|
| The rename, `vfat_rename()` | I write the new line with the name. Size and first block belong to the **file**. It fills them in at its next save (`mark_inode_dirty()`) |
| `fsync()` of the folder | I save the **folder's** lines. All of them are up to date |
| `fsync()` of the file, before the rename | I filled in the **old** line. Done |

Each is right alone. After the rename nobody fills the new line before it goes to the disk. It says: size 0, no first block.

## Steps

`a` holds 39000 bytes and was saved long ago. The user does `mv a b`, a careful program also saves the folder.

| Step | Who | Line `a` in memory | Line `b` in memory | Lines on the disk | After a power cut |
|---|---|---|---|---|---|
| 1 | before | 39000 bytes | none | `a`: 39000 | whole |
| 2 | rename writes the new line, deletes the old one | deleted | **0 bytes** | `a`: 39000 | whole |
| 3 | `fsync(folder)`, or the kernel writes old blocks by itself | deleted | **0 bytes** | **`b`: 0 bytes** | **gone** |
| 4 | up to 30 seconds later the file fills in its line | deleted | 39000 | `b`: 0 bytes | gone |
| 5 | up to 30 seconds after that the folder's block is written again | deleted | 39000 | `b`: 39000 | whole |

**The hard step is 3:** the careful program makes it worse. Without `fsync(folder)` the file is safe until second 20 to 30.
With it, the file is gone at once.

## Result

Each try: one step, a save of the folder, the disk as it is at that instant, mount, read.

| Step, then `fsync(folder)` | newest | After the power cut | with the trial fix |
|---|---|---|---|
| rename `a` to `b` | file destroyed **20 of 20** | `a` gone, `b` 0 bytes of 39000 | 0 of 20 |
| move `a` to another folder, both folders saved | file destroyed **40 of 40** | `a` gone, `other/a` 0 bytes | 0 of 40 |
| new file, `fsync`, rename over the old one | confirmed save lost **20 of 20** | old text, the new file is gone | 0 of 20 |
| delete, new folder | right, 40 of 40 | | 0 wrong of 40 |

Mounted normally and with `flush`, the option desktops use for sticks: the same.
Ubuntu 6.8.0-163, a virtual machine reset in one instant: 5 of 5 renamed files empty, 5 of 5 confirmed saves lost.
exFAT, NTFS, ext4, XFS: 0 lost in the same test.

**Nobody asks for a save.** A program writes `x.part` for 10 seconds, closes it and renames it to `x`, the way browsers download.

| Seconds after the rename | On the stick (`flush`) | with the trial fix |
|---|---|---|
| 2 | `x.part`, whole | `x.part`, whole |
| 22 to 52 | **`x`, 0 bytes** | `x`, whole |
| after 52 | `x`, whole | `x`, whole |

Pull the stick out in those 30 seconds and the download is gone. Two more runs, with an `fsync` before the rename: the same 30 seconds.
Mounted without `flush` and without that `fsync`, the file was never empty in this test.
Six plain `mv`, 1.5 seconds apart: 5 of 6 files were empty on the stick from second 31 on.

## The second hole: a folder made since the stick was plugged in

`fat_alloc_new_dir()` puts the first block of a **new** folder on the save list of the folder **above** it. As long as the disk stays
mounted, `fsync(new folder)` finds nothing on its own list and saves nothing.

    in such a folder, then fsync(folder):  careful save lost 20 of 20, rename not saved 20 of 20
    with the trial fix:                    0 of 40

## A new change from December 11, 2026 repeats the belief

`ff7e4b7fa04` "fat: support O_TMPFILE on vfat": a program can now write a file without a name on FAT and give it a name at the end.
It is in the tree after 7.4 and in no release yet. Its text says it does "what vfat_rename() does for a new name: add the directory entry,
attach the inode at its position and let the inode write fill in the start cluster and the size". So it has the same gap.

    write 105000 bytes without a name, fsync(file), give it a name, fsync(folder), power cut

| | whole | 0 bytes | missing |
|---|---|---|---|
| newest kernel, no name first | **0 of 20** | 6 | 14 |
| newest kernel, ordinary new file | 20 of 20 | 0 | 0 |
| no name first, with the trial fix | 20 of 20 | 0 | 0 |

- The folder was made after the mount and then saved with a full `sync`. Its first block (512 bytes, 16 lines) still belongs to the folder above.
  2 lines are `.` and `..`, the next 14 files are the 14 missing ones. That is the second hole, and a full `sync` does not close it.
- The other 6 have their line in the folder's second block. That block is saved, with size 0.

**Against this:** the change was made for systemd's boot loader installer. Today's systemd code saves the file once more **after** it gets its name
(`link_tmpfile_at()`), so it is safe. Older kernels refused such files on FAT, and programs went through a rename, with the first hole.
So this adds no new danger to them. It is a second place to fix, and it can be fixed before anybody has it.

## Who meets it

    a stick, a file renamed on it or downloaded to it     bad for about 30 seconds, from second 20 to 50
    pulled out without "eject" 1 time in 10, at a random  30 / 120 = 1 in 4 of those pulls hits it
      moment in the first 2 minutes
    so                                                    1 in 40 such uses. My guess for "1 in 10", not measured

- Boot partition: it needs a power cut within a minute after an update. Rare for one PC, but the PC may then not start.
- "Eject" and `sync` save everything. People who use them are safe.
- A file is safe again when it was saved once more **after** the rename.

## Model

`model/FatRename.tla`: one rename, the file's turn, the folder's save, the kernel's own writes, a power cut at any moment.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 4 | the file is under no name whole, 3 steps |
| `asis-saved.cfg` | 4 | "saved", but `b` is empty, 3 steps |
| `fixed.cfg` | 4 | both rules hold |

## Trial fix

`fix-sketch.diff`, two small parts: the rename fills in the new line itself, before the block can go to the disk, and the save of a folder
also writes the list of the folder above. 0 wrong of 220. A sketch, not a patch: `msdos` mounts have their own rename and need the same.

What a program can do today: `fsync` the file again after the rename. Then its line is right.

## Run it

Needs root, python3, dmsetup, `mkfs.vfat`. A scratch disk file in `/tmp/cut`, no real stick.

    sudo python3 power_cut.py flush 5
    sudo python3 plain_rename.py flush 1.5
    sudo python3 download.py flush 10
    sudo python3 unnamed_file.py 20 tmp      # needs a kernel newer than 7.4

With a real stick you don't care about: copy a file, wait a minute, `mv a b`, `python3 -c "import os; os.fsync(os.open('.', 0))"`,
pull it out, plug it in, `ls -l`.

## Your turn (no answers here)

1. In the steps table, swap steps 3 and 4. What is on the disk after a power cut? Which of the two orders does the kernel promise?
2. ext4 keeps size and place in the inode, not in the folder. Which cell of the table can't go wrong there?
3. A new file `n` with `fsync(n)` and nothing else: is its line complete? Compare with the table for "the file, before the rename".
