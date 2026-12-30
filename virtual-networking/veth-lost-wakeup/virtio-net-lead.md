# Open lead: the same order gap in virtio_net

Status: **not proven** on a real machine. Newer results, with a second bug that is reproduced, are in [virtio-stuck-receiver](../virtio-stuck-receiver/). This page records what the source shows on December 30, 2026, and what is still to check. Do not report it as a bug from this page.

Source read: mainline at [f69035c81d7](https://github.com/torvalds/linux/commit/f69035c81d7), `drivers/net/virtio_net.c` and `drivers/virtio/virtio_ring.c`.

## The code

```c
static void virtqueue_napi_schedule(struct napi_struct *napi,
                                    struct virtqueue *vq)
{
        if (napi_schedule_prep(napi)) {   /* full barrier */
                virtqueue_disable_cb(vq); /* write 1: tell the host, no interrupts */
                __napi_schedule(napi);    /* write 2: SCHED_THREADED = 1 */
        }
}
```

The receive interrupt calls this function. As in veth, nothing orders write 1 against write 2.

## The run to prove or rule out

`no_interrupt` is the flag the host reads in the older interrupt style. 1 means the host stays silent when it adds a packet.

| Step | Processor | What happens | `no_interrupt` in memory | `SCHED_THREADED` |
|---:|---|---|---:|---:|
| 1 | A | receive interrupt, claims the work | 0 | 0 |
| 2 | A | writes 1, not visible outside A yet | 0 | 0 |
| 3 | A | sets the thread bit, visible at once | 0 | 1 |
| 4 | B | thread already awake, writes 1 itself, empties the ring | 1 | 1 |
| 5 | B | writes 0 to turn interrupts on, finishes, goes to sleep | 0 | 0 |
| 6 | A | the write from step 2 becomes visible | **1** | 0 |
| 7 | host | adds packets, reads 1, sends no interrupt | 1 | 0 |

## What it needs, all at once

1. A processor that can reorder two writes, such as ARM64.
2. Threaded NAPI turned on.
3. A receiver thread that is already awake on another processor.
4. A host that does not offer `VIRTIO_RING_F_EVENT_IDX`. In a small search over write orders, the newer event index style did not get stuck.

## Compare

| Path | Mark, then signal | Order forced by |
|---|---|---|
| veth, before the fix | `rx_notify_masked`, thread bit | nothing |
| veth, after the fix | same | `smp_wmb()` |
| virtio_net receive | `virtqueue_disable_cb()`, thread bit | nothing found |
| virtio_net send | disables interrupts before the claim | full barrier in `napi_schedule_prep()` |
| Hyper-V `netvsc` | `hv_begin_read()`, thread bit | `virt_mb()` inside it |

## Still to check

- The kernel's memory model and the ARM64 model, with herd7.
- Anything that restarts a stuck queue, such as refill work or the send path.
- Which hosts leave out event index.
- Whether a fix is already posted. The veth commit says a change in the shared code can follow separately.
