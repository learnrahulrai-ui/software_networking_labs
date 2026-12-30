# Containers on btrfs: change a file's permissions, lose the file

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026), 6.18.44, and Ubuntu's 6.8.0-163.
No earlier report found (three web searches, three mailing-list threads read; lore.kernel.org refused access). Not sent.

**Harm:** a file that came with the container image has **0 bytes** after a power cut or a crash. Nobody wrote to it.

**Class:** stale decision (5 of 5, class closed).

**Setup:** nothing special. overlayfs with default options on btrfs, the layout Docker calls `overlay2`.

## The two beliefs

A container may not change the image's files. At the first change, even a `chmod`, overlayfs makes a **hidden copy**,
then gives the copy the file's name. On btrfs the copy is a **clone**: it shares the old blocks, no data is written.

| Where | It believes |
|---|---|
| overlayfs, `ovl_copy_up_file()`, Sep 2016 (2ea98466491b) | A clone is finished at once. Jump over the end of the function. The save sits at that end, since Oct 2016 (641089c1549d) |
| btrfs, saving a folder | A name in the folder must survive. If that file was never saved itself, write it down with **size 0** |

Each is right alone. A program that creates a file and never saves it can't complain. But here the program created nothing.

The kernel's own documentation promises the opposite, `Documentation/filesystems/overlayfs.rst`, 2026:

> The fsync during copy up only guarantees that if a copy up is observed after a crash,
> the observed data is not zeroes or intermediate values from the copy up staging area.

## Steps

`/etc/app.conf` came with the image, 2040 bytes.

| Step | Who | Size in memory | Size on the disk | Name on the disk? | Container sees after a power cut |
|---|---|---|---|---|---|
| 1 | `chmod 600 /etc/app.conf`: overlayfs clones the file | 2040 | **0** | no | the image's file, 2040 bytes |
| 2 | clone worked: jump over the save | 2040 | **0** (should be 2040) | no | 2040 bytes |
| 3 | the copy gets its name | 2040 | 0 | only in memory | 2040 bytes |
| 4 | somebody edits `/etc/hosts` and saves the folder `/etc` | 2040 | 0 | **yes** | **0 bytes** |
| 5 | up to 30 seconds later btrfs saves everything | 2040 | 2040 | yes | 2040 bytes |

**The hard step is 4:** it is a careful save of *another* file that destroys this one. Without it, nothing is lost.

## Result

Each try: one harmless step, one save by somebody else, the disk as it is at that instant, mount, read.

| Step on the image's file | Then | btrfs | btrfs with the trial fix | XFS | ext4 |
|---|---|---|---|---|---|
| `chmod` | another file saved the careful way | empty **10 of 10** | 0 | 0 | 0 |
| `chown` | folder saved | empty **10 of 10** | 0 | | |
| `touch` | another file saved the careful way | empty **10 of 10** | 0 | | |
| rename | folder saved | empty **10 of 10** | 0 | 0 | 0 |
| second name (`ln`) | folder saved | empty **10 of 10** | 0 | 0 | |
| open for writing, write nothing | another file saved the careful way | empty **10 of 10** | 0 | | |
| nothing | another file saved the careful way | 0 of 10 | | | |
| `chmod` | nothing | 0 of 10 | | | |

"The careful way" is what editors do: new file, `fsync`, rename over the old one, `fsync` the folder.

6.18.44: `chmod` 5 of 5, rename 5 of 5, controls 0 of 10.
Ubuntu 6.8.0-163, a virtual machine reset in one instant: 10 of 10 files empty, twice. Files left alone: all fine.

**A whole database.** An SQLite database with 1000 rows comes with the image. The program adds one row in WAL mode, with the
safe default `synchronous=FULL`, and gets "done".

| Place | After the power cut |
|---|---|
| container on btrfs | wrong **8 of 8**: 520192 bytes before, **0 bytes** after. SQLite says "no such table" |
| container, trial fix | 1001 rows, 8 of 8 |
| container, mount option `fsync=strict` | 1001 rows, 8 of 8 |
| no container, same btrfs | 1001 rows, 8 of 8 |

SQLite saves the folder when it creates its WAL file. That is step 4, done by the program itself.
Not counted: with SQLite's default journal mode the last row is lost on a plain disk as well. That is its own documented choice.

## Who meets it

- btrfs is the default on Fedora's desktop versions. Podman uses overlayfs there by default.
- Docker picks `overlay2` on btrfs too, since version 23.0 ("btrfs and zfs are now opt-in").
- Most servers run ext4 or XFS. They are **not** affected.

The hole is open from the first touch of a file until btrfs saves everything: 30 seconds at most.

    20 containers started a day x 30 seconds     = 600 seconds a day
    600 / 86400                                  = 1 / 144 of the time
    one power cut or crash per machine per year  = 1 chance in 144 a year, for each machine

An upper limit: it counts every start as one that touches an image file and saves its folder.
What is lost: the file inside this container, and rows committed in those seconds. The image still holds the original file.
A new container from the image is fine. **The old container stays broken**, also after a restart.

## Model

`model/ClonedCopy.tla`: the clone, its name, saves of the folder, the full save, a power cut at any moment.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 5 | 0 bytes seen, 4 steps |
| `fixed.cfg` | 6 | fine |
| `copied.cfg` (a real copy instead of a clone) | 6 | fine |

## Trial fix

`fix-sketch.diff`, one jump: after a clone, go to the save instead of past it. A sketch, not a patch.
The cost: one save per cloned file. A real copy pays it already.
XFS shows no loss: as I read it, it writes clone and name to the disk in order. The jump could stay for file systems that promise this order.

Until then: the overlay mount option `fsync=strict` avoids it (0 of 8), on kernels that have it.

## Run it

Needs root, python3, `mkfs.btrfs`, overlayfs. It works on a scratch disk file in `/tmp/cut`.

    sudo python3 power_cut.py btrfs 5 chmod:editor rename:folder nothing:editor chmod:nothing
    sudo python3 sqlite_power_cut.py wal container 4
    sudo python3 sqlite_power_cut.py wal plain 4

## Your turn (no answers here)

1. In the steps table, which single cell is a lie to overlayfs, and which to btrfs?
2. Swap steps 1 and 4. What does the container see after a power cut now? Fill in the row.
3. `ln` gives the file a second name. How many names does the empty file have after the cut?
