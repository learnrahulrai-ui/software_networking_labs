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
Results so far are in the table at the end of `../LOG.md`.
