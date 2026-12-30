# A cached volume throws away its only safe copy

State: reproduced on Linux f69035c81d7 (Dec 29, 2026) with emulated disks. No report or patch found. Not tried on real disks.

## Two beliefs about one copy

LVM cache: a small fast disk in front of a big slow one. "Demote" means: copy a block back to the slow disk, forget it on the fast one.

| Who | Belief | Where |
|---|---|---|
| Copy step | "The slow disk said done, so the block is there" | `mg_full_copy()`, `drivers/md/dm-cache-target.c` |
| Forget step | "What the list no longer points to is safe elsewhere", so it commits the list | `mg_update_metadata()`, case `POLICY_DEMOTE` |

Done means accepted, not safe. The slow disk may hold it in volatile memory. `commit()` saves the list, never the slow disk.

Four sister drivers save the data first: thin and clone (fixed Dec 2019), snapshot merge (fixed Jan 2021), and writecache.

## Steps, with real values (block = 64 KB)

| Step | Fast disk | Slow disk, on media | Slow disk, in memory | List says |
|---|---|---|---|---|
| 1. Write 256 blocks, `fsync` | 256 new | nothing | nothing | all on fast, changed |
| 2. 6 s idle: copied back | 256 new | nothing | 256 new | all on fast, unchanged |
| 3. Read another 8 MB area for about 2 minutes: 128 blocks demoted | 128 new | nothing | 256 new | 128 on fast, 128 on slow |
| 4. Power cut | 128 new | nothing | gone | 128 on fast, 128 on slow |
| 5. Read back | | | | **128 good, 128 lost** |

No save command reached the slow disk after step 1. Reading alone caused the loss.

Control: slow disk without volatile memory, same steps, 128 demoted, 256 of 256 good.

## Who meets it

- LVM cache in writeback mode (`--cachemode writeback`, not the default) and a slow disk with its write cache on, which is normal for hard disks.
- Blocks are demoted whenever the busy area moves. Any later `fsync` on the volume makes the slow disk safe again.
- So data is lost if power fails after a demote and before the next save, and before the disk writes its memory out by itself, usually seconds.

## Not checked

- Real disks. The emulated one keeps its memory until told, a real one does not.
- Older kernels.
- A 2015 dm-devel thread on failure in writeback mode exists. The archive could not be read, so it may discuss this.
- No model yet.

Run: `../test-machine/run.sh repro.sh 3G 190` and the same for `control.sh`.
