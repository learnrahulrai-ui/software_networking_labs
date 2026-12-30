# Test machine for power cuts

One computer. No real disk is touched.

1. Get Linux f69035c81d7 and apply `test-kernel.patch` (test only, never for real use).
2. Build it for User Mode Linux: `make ARCH=um`, with the RAID, device mapper, null_blk (memory backed) and SMP options on.
3. Put the `linux` file here. Build the checker: `gcc -O2 -o vfy vfy.c -lpthread; gcc -O2 -o hot hot.c -lpthread`.
4. Run a script inside: `./run.sh ../cached-volume-loses-saves/repro.sh 3G 190`.

What the patch adds:

| Change | Why |
|---|---|
| null_blk: a cached overwrite stays in the cache | Without it, an overwrite goes straight to the media. A power cut then never loses one |
| null_blk: `cut` | Stops all emulated disks at one moment |
| null_blk: `cut_keep` | Percent of unsaved pages that reach the media anyway |
| dm-cache: `flush_first` | Trial fix, off by default |
| RAID 5: `skip_copy_fix` | Trial fix, off by default |
| RAID 10: `reshape_fix` | Trial fix, off by default |
| LVM RAID: `reread_fix` | Trial fix, off by default |
| btrfs: `defrag_dio_fix` | Trial fix, off by default |
| RAID 1 and 10: `split_fix` | Trial fix, off by default |
| NVMe: `ana_wait` | Turns the rule from before Oct 8, 2026 back on |

The first line is a fault in the emulated disk itself, in `null_insert_page()`. Anyone who tests power loss with null_blk
misses lost overwrites. Not reported yet as far as I could find. I searched only briefly.

`crash-one.sh` builds a stack, writes tagged blocks with syncs, cuts power, puts it back together and checks each block.

`snapfuzz.sh` does the same with thin volumes and snapshots, `blkfuzz.sh` with loop, encrypted and compressed disks. `lvfuzz.sh` does the same with LVM commands. `mdfuzz.sh` gives random `mdadm` and sysfs commands to an array while tagged blocks are written and checked. Set `LV`, `N`, `SEED`, `OPS`.
