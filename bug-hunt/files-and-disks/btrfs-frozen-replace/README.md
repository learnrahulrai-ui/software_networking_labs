# btrfs: a disk replacement started during a backup freeze turns the file system read-only

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026) and 6.18.44. No report found. Not sent.

**Harm:** every write fails until the file system is unmounted and mounted again. No data is lost.

**Class:** stale decision (2 of 5). A promise in a comment that is no longer true.

## The promise

`fs/btrfs/super.c`, `btrfs_unfreeze()`, written Sep 26, 2022 (a05d3c915314):

    Make sure the fs is not changed by accident ...
    And since the fs is frozen, no one can modify the fs yet, thus
    we don't need to hold device_list_mutex.

`btrfs replace start` can. It is from Dec 16, 2012 (3f6bcfbd4149) and never asks "is this frozen?".
Other btrfs commands ask, with `mnt_want_write_file()`. Ten years between the two.

## Steps

| Step | What happens | Disks in the list | Good label on each? |
|---|---|---|---|
| 1 | A backup tool freezes the file system | A | yes |
| 2 | `btrfs replace start A B`. B is put in the list. Then it waits for the thaw | A, **B** | A yes, **B empty** |
| 3 | Thaw. btrfs reads the label of every disk in the list | A, B | B: "modified unexpectedly" |
| 4 | It decides that something else wrote to its disks, and goes read-only | | |

**The hard step is 2:** the command does wait, but only after it has changed the list.

## Result

| Run | Replacement | Mounted as | New file |
|---|---|---|---|
| Started during the freeze | fails | **ro** | **refused** |
| Started after the freeze | done, 0 errors | rw | works |

    BTRFS: error in btrfs_unfreeze: super block on devid 0 got modified unexpectedly
    BTRFS info: forced readonly

## Who meets it

Backup tools for virtual machines freeze the guest's file systems for a moment.

    freeze of 1 second, once a day      = 1 / 86400 of the time
    one replacement started per year    = 1 chance in 86400 a year

Very rare for one machine. A slow freeze of 60 seconds makes it 1 in 1440.

## Run it

    sudo ./freeze_replace.sh
    sudo ./freeze_replace.sh apart

It makes, uses and deletes only its own image files in the current folder.

## Your turn (no answers here)

1. Find the line that puts B in the list, and the line that waits. Which comes first?
2. Two places could be fixed. One of them would block every freeze for as long as the copy runs. Which one, and why?
3. Which other btrfs commands change the disk list? Do they ask first?

## Not checked

- lore.kernel.org refused access. A web search found no report of this pair.
