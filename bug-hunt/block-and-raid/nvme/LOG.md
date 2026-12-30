# Log: NVMe

Source read: Linux f69035c81d7, Dec 29, 2026. No NVMe hardware. The kernel's own NVMe target over loop, one computer.

## Finds

None that survived.

## Leads

| Lead | Phrase | New change | State |
|---|---|---|---|
| Read hangs when the disk behind the target is gone | "This allows otherwise retryable native multipath requests to reach path error handling" | 3b90e37012c, Nov 20, 2026 | Half true, see below |
| Good data returned as an error | "A NULL ki_complete ask for synchronous execution" | none, old | Dropped: a fix is posted, "nvmet: retry a buffered request that was only partly completed". Needs `buffered_io`, off by default |

### Read hangs, in numbers

The host has no retry limit for path errors (`nvme_failover_req()`), and picks the same path again if there is only one.

| Disk behind the target answers | Host |
|---|---|
| I/O error | read fails at once |
| Transport error, every time | read waits for good, state D. About 85,000 retries a second, about 1 processor busy. Ends when the disk works again |

Then I tried a real case: the disk behind the target is an iSCSI disk whose storage box goes away.
The iSCSI disk turns to "offline" and answers with a plain I/O error, so the host's read fails at once. No hang.

So the hang needs a disk that keeps answering "transport error" for ever. I made that with error injection. I found no ordinary disk that does it.
Ruled out for now.

## Read, nothing found

Target file backend, block backend, freeze protection (Nov 16), write zeroes limit (Nov 18), I/O charged to a cgroup (Dec 17).

## Random multipath tests

`../test-machine/nvfuzz.sh`: two paths to one namespace, over loop or TCP, backed by a disk or a file. While 6 writers write and check
tagged blocks, random commands change path states, path choice, the size, remove and add a path, add and remove a second namespace.
The counts are in `../LOG.md`, under "Random command tests".

Result: 32 runs, 31 clean, 0 wrong blocks. One run ended with I/O errors and repeats with its seed (8934). It led to the next part.

## Handover between two paths: waited before October 2026, fails now

Not a finished find: no model, no worksheet, and the change was made on purpose. Written down so that it is not lost.

| Who | Belief | Where |
|---|---|---|
| Host, since Oct 8, 2026 (0374b39b72f) | "A path marked inaccessible can not serve anything, so it is no path. No path left: fail" | `nvme_available_path()`, `drivers/nvme/host/multipath.c` |
| Storage that hands a disk from one controller to the other | "For a moment both are inaccessible. The host waits" | true until then |

| Step | Port 1 | Port 2 | Kernel today | Rule before Oct 8 |
|---|---|---|---|---|
| 1. ext4 on the disk, a program saves files | optimized | inaccessible | works | works |
| 2. handover starts | inaccessible | inaccessible | **I/O error at once, ext4 aborts its journal** | waits |
| 3. 0.05 or 0.5 s later | inaccessible | optimized | too late | goes on, nothing lost |

- 3 of 3 runs failed today. 2 of 2 were fine with the old rule, with a gap of 0.5 and 2 seconds.
- With the state "change" in between, today's kernel waits too. So storage that uses "change" is safe. I do not know which products do not.
- Who meets it: servers with network storage behind two controllers. Not home users.

Scripts and logs: `handover/`. The old rule is `ana_wait` in `../test-machine/test-kernel.patch`.
