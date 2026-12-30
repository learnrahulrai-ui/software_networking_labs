# btrfs: replacing a disk while fstrim runs

**Status:** known, fixed by d263246fbde. Here as a worked example of the kind of bug this hunt wants.

**Harm:** files lost on the new disk. The copy says it finished with 0 errors.

## Two beliefs about one empty map

The new disk has a map of used space. During the copy the map is empty.

| Code | Reads "empty" as |
|---|---|
| disk replace | Not filled in yet. I fill it in at the end |
| fstrim | Nothing here. Erase it |

Both are right when read alone.

## Steps

1. Disk A holds 7 files of 100 MiB. `btrfs replace` copies A to B.
2. The copy writes f1 to B at 100 MB/s. B's map is still empty.
3. `fstrim` runs, as many systems do by themselves once a week. It sees an empty map and erases B.
4. The copy goes on. It never looks back.
5. At the end B becomes the only disk.

## Result, kernel 6.18.44

| Run | Errors reported by the copy | Damaged files |
|---|---|---|
| Copy alone | 0 | 0 of 7 |
| Copy + fstrim | 0 | **7 of 7** |

Logs: `copy-alone.log`, `copy-with-fstrim.log`.

## Run it

    sudo ./repro.sh plain
    sudo ./repro.sh trim

The script makes, uses and deletes only its own image files under `/tmp/bt`. It needs root.

## Who meets it

    copy time of 4 TB at 200 MB/s = 4000000 MB / 200 MB/s = 20000 s = 5.6 hours
    one week                      = 168 hours
    chance that the weekly fstrim lands in the copy = 5.6 / 168 = 3.3 %

## Your turn (no answers here)

1. Write down when the map is empty, when it is filled, and who reads it in between.
2. The fix could go in the reader or in the writer. Which one breaks fewer other readers?
3. Name one more job that reads the same map. What would "empty" mean to it?
