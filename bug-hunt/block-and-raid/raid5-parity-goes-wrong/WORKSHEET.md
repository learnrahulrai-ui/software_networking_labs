# Worksheet: RAID 5 parity

No answers here. Read `raid5_store_skip_copy()` and `async_copy_data()` in `drivers/md/raid5.c`, and `folio_wait_stable()` in `mm/page-writeback.c` first, twice.

## The set-up

- RAID 5 on 5 disks, a mounted file system.
- The user turns on `skip_copy`. Nothing is restarted.
- One program keeps changing a page. Another calls `sync`.

## Phrases to stop at

| Phrase | Where | Ask |
|---|---|---|
| "Don't copy data from bio to stripe cache" | `raid5.h` | who may still change the data then? |
| `BLK_FEAT_STABLE_WRITES` | `raid5_store_skip_copy()` | who reads this, and when? |
| `SB_I_STABLE_WRITES` | `fs/super.c`, `fs/inode.c` | is it the flag, or a copy of it? |
| "wait for writeback to finish, if necessary" | `mm/page-writeback.c` | who decides what is necessary? |
| `rmw_level` | `raid5.c` | which old values does a small write trust? |

## Lines of attack to try

1. List every moment at which the array reads the user's page.
2. List every moment at which the flag is copied from one place to another.
3. For each copy: what if the original changes afterwards?
4. Is a wrong parity ever put right by later writes? On how many disks?
5. Which other device types ask pages to hold still? Can they start asking while mounted?
6. Which users of the array have no file system at all?

## Fill in, one row per step

| Step | Flag on the array | Flag in the file | Page in memory | Value used for parity | Value on disk | Parity |
|---|---|---|---|---|---|---|
| mount | | | | | | |
| `skip_copy` = 1 | | | | | | |
| program writes 1 | | | | | | |
| write to disk begins | | | | | | |
| program writes 2 | | | | | | |
| disk takes the page | | | | | | |
| next small write to the same block | | | | | | |
| a different disk is lost, its block is rebuilt | | | | | | |

## Then answer

- Which files are damaged: the busy one, or others?
- Why does every read look fine until a disk is lost?
- Why do 3 disks behave better than 5?
