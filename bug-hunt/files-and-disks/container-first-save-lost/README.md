# Containers on ext4: the first save to a file from the image is lost in a power cut

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026), 6.18.44, and Ubuntu's 6.8.0-163.
No earlier report found (two web searches and one mailing-list thread read; lore.kernel.org refused access). Not sent.

**Harm:** a program in a container changes a file, saves it, gets "success", the power fails, and the old file is back.

**Class:** stale decision (4 of 5). Sister of `../ext4-defrag-loses-saves/`: the same number is forgotten, by other code.

**Setup:** nothing special. overlayfs with default options on ext4, the layout Docker calls `overlay2`.

## The two beliefs

A container sees the image's files, but may not change them. At the first change, overlayfs makes a **hidden copy**
in the container's own folder, saves the copy, and then gives it a name. From then on the program works on the copy.

| Where | It believes |
|---|---|
| overlayfs, `Documentation/filesystems/overlayfs.rst`, 2026 | "fsync on a file also persists the parent directory changes ... metadata durability during data copy up effectively comes for free" |
| ext4, `fdatasync()`, Dec 2009 (b436b9bef84d) | A name in a folder is not needed to read the *data*. So `fdatasync()` need not wait for it |

Each is right alone. overlayfs talks about `fsync()`. But programs also save with `fdatasync()`, `O_DSYNC` and `msync()`,
and overlayfs hands those to ext4 as they are.
In the mail thread of March 2026 about that sentence, the first draft spoke of `fsync` and `fdatasync`. The final one dropped `fdatasync`.

Without its name the hidden copy can't be found after a restart. The container then sees the image's old file again.

## Steps

Journal step 5 is open. "Number" is the step that `fdatasync()` waits for.

| Step | Who | Hidden copy | Name on the disk? | Number | Step on the disk |
|---|---|---|---|---|---|
| 1 | program opens `/etc/app.conf` for writing. overlayfs copies it and saves the copy | old text | no | 5 | **5** |
| 2 | overlayfs gives the copy its name, in step 6 | old text | **no**, only in memory | **5** (should be 6) | 5 |
| 3 | program writes "NEW" and calls `fdatasync()`. 5 is done: nothing to wait for | **NEW** | no | 5 | 5 |
| 4 | "saved" | NEW | no | 5 | 5 |
| 5 | power cut before step 6 closes (up to 5 seconds) | NEW, but without a name | **no** | | |
| 6 | restart: the container sees | | | | **old text** |

**The hard step is 2:** the program never created a file. It can't know that there is a new name to save.

## Result

Each try: a file from the image, one change, one save, the disk as it is at that instant, mount, read.

| Save | ext4 | ext4, no container layer | ext4 with the trial fix | XFS | btrfs |
|---|---|---|---|---|---|
| `fdatasync()` | lost **10 of 10** | 0 | 0 | 0 | 0 |
| `O_DSYNC` write | lost **10 of 10** | 0 | 0 | 0 | 0 |
| `mmap` + `msync()` | lost **10 of 10** | 0 | 0 | 0 | 0 |
| `fsync()` | 0 of 10 | | 0 | 0 | 0 |

6.18.44 and Ubuntu 6.8.0-163: `fdatasync()` and `O_DSYNC` lost, `fsync()` kept.

## Who meets it

Every container host on ext4 has the hole. It is open only in the first seconds:

- only the first change to each file that came with the image
- only until ext4 closes its journal step: 5 seconds at most, less if anything else on the disk is saved
- files in a volume are not affected, and most databases live in a volume

    20 containers started a day x 5 seconds      = 100 seconds a day
    100 / 86400                                  = 1 / 864 of the time
    one power cut or crash per host per year     = 1 chance in 864 a year, for each host
    a company with 1000 hosts                    = about once a year, somewhere

An upper limit: it counts every start as one that saves such a file with `fdatasync()`.
**SQLite is not a victim.** In its safe modes (`WAL`, or `synchronous=EXTRA`) it saves a helper file or the folder too, and that
closes the journal step: 0 of 8 lost in a container. In its default mode it loses the last commit 8 of 8 times on a plain
disk as well. That is SQLite's own documented choice, so it proves nothing here.

## Model

`model/HiddenCopy.tla`: the copy, its name, one save, a journal, a power cut at any moment.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 12 | "saved", but the old file is back, 5 steps |
| `asis-fsync.cfg` | 24 | fine |
| `fixed.cfg` | 30 | fine |

## Trial fix

`fix-sketch.diff`: ext4 already knows the special moment. Its own comment says "this can happen only for tmpfile being
linked the first time". One more call there writes the step into the number. A sketch, not a patch.
The other place would be overlayfs: ask for a full `fsync()` each time. That costs every later save, and misses `msync()`.

## Run it

    gcc -O2 -static -o ovl_save ovl_save.c && sudo cp ovl_save /usr/local/bin/
    sudo bash run.sh

It makes a scratch disk in `/tmp/os` and stops only that one. `power_cut.py` takes a copy of the disk at one instant
instead, and knows ext4, XFS, btrfs and f2fs. It needs `dmsetup`.

## Your turn (no answers here)

1. In the steps table, which cell is false only because of overlayfs, and which only because of ext4?
2. The second save to the same file, one second later: lost too, or kept? Fill in a new row.
3. XFS keeps every save here. What must XFS write down when a file gets its first name?
