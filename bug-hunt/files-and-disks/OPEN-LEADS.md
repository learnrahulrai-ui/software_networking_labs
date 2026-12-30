# Open leads

Read in the source, not shown on a running system. None is a confirmed bug.
Source: Linux f69035c81d7.

## 1. vhost_net: the kick that nobody hears

**State:** open. Read only. **Class:** no owner.

**Phrase:** `vhost_net_busy_poll()`, `drivers/vhost/net.c`

    else if (!poll_rx) /* On tx here, sock has no rx data. */
            vhost_enable_notify(&net->dev, rvq);

`vhost_enable_notify()` answers "true: the guest added buffers while you were not listening".
The answer is not used.

| Step | Who | What | Guest kicks heard? | Packets held by vhost |
|---|---|---|---|---|
| 1 | receive side | Took 64 packets off the tun ring. The guest has no buffers. Waits for a kick | yes | 64 |
| 2 | send side | Starts to busy poll. Turns the receive kick off | **no** | 64 |
| 3 | guest | Adds 256 buffers. Sees "no kick wanted". Sends none | no | 64 |
| 4 | send side | Looks at the tun ring: empty, the 64 are in vhost's own batch. "No data" | no | 64 |
| 5 | send side | Turns the kick on again. The answer "true" is dropped | yes | 64 |
| 6 | receive side | Waits for a kick that was due in step 3 | yes | 64 |

- **Heals when:** the guest sends anything, or adds buffers again.
- **Needs:** busy polling on in vhost, and a guest without event index. With event index the write in step 5 makes the guest kick anyway.
- **Hard step:** 4. "The ring is empty" and "there is nothing to deliver" are two different facts.
- **Next:** a test with a guest that only receives.

## 2. Shared disk tags: the wake goes to the wrong queue

**State:** open. Read only. It heals. **Class:** unfairness.

**Phrase:** `__sbitmap_queue_wake_up()`, "wake as many waiters as tags were freed".

Two disks share 32 tags. Each may hold 16.

| Step | What | Tags used by A | Tags used by B |
|---|---|---|---|
| 1 | B holds 16, has 8 more waiting. A has 1 waiting | 0 | 16 |
| 2 | 8 of B's tags come back. 8 waiters are woken, all B's | 0 | 8 |
| 3 | B's waiters take 8. B is at its share again | 0 | 16 |
| 4 | More come back. A woken B waiter is over its share and sleeps again. It does not pass the wake on | 0 | 16 |

A waits though 16 tags are free. It moves again with B's next completions, or after about 30 seconds.

- **Why it stays a lead:** a delay that heals, not lost data.

## 3. Lockless RAID bitmap: one look, then a long wait

**State:** model only. **Class:** stale decision, same family as `raid-old-disk-returns/`.

**Phrase:** `md_llbitmap_daemon_fn()`, `drivers/md/md-llbitmap.c`

    if (llbitmap->mddev->degraded)
            return;

One look at the top. Then it waits up to 30 s for writes that are still on their way.
A disk that hangs for 30 s and then fails is exactly when both happen.

| Step | Mark | Disk B |
|---|---|---|
| 1 Write on its way to A and B | dirty | hangs |
| 2 Cleaner: nothing missing. It waits for the write | dirty | hangs |
| 3 B fails. The write ends, on A only | dirty | gone |
| 4 Cleaner goes on and wipes the mark | **clean** | gone |
| 5 B returns. Nothing is marked. Nothing is copied | clean | old data |

- Model: `raid-old-disk-returns/model/lockless/`, `asis.cfg` finds it in 7 steps.
- First test run missed the window: the array was idle, so the write waited before it was marked.

## 4. ext4 `buffered_iomap`: "synced" before the size is

**State:** open. First run kept the data. **Class:** two owners of one number.

**Phrase:** commit ee6539fc9eb0, Oct 9, 2026:
"i_disksize may lag i_size transiently, but this is observable only to callers that read i_disksize directly."

A direct write with `O_DSYNC` is such a caller. It promises the data survives a power cut.

| Step | Size in memory | Size on disk |
|---|---|---|
| 1 File of 1000 bytes, synced | 1000 | 1000 |
| 2 `ftruncate` to 1 MiB. The last block must be zeroed first, so the disk size waits | 1048576 | 1000 |
| 3 Direct synced write of 4096 bytes at 512 KiB. It starts the zeroed block, but does not wait for it | 1048576 | 1000 |
| 4 If the zeroed block is slower than the new data, the write returns "synced" | 1048576 | **1000** |
| 5 Power cut | | 1000: the 4096 bytes are past the end |

- **Needs:** the new mount option, off by default, and a power cut within seconds.
- **Next:** slow down that one block and run it again.
