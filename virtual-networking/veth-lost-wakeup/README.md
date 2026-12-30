# veth lost wake-up on ARM64

A packet can sit in a veth ring for good, on a healthy machine, because two writes made by one processor become visible to another processor in the opposite order.

- Fix studied here: Linux commit [3eebbf8fa99](https://github.com/torvalds/linux/commit/3eebbf8fa99), `veth: order rx_notify_masked store before __napi_schedule()`, applied December 15, 2026.
- Change that opened the gap: [68468d8c4cd4](https://github.com/torvalds/linux/commit/68468d8c4cd4), kernel v5.17.
- Source read for this page: mainline at [f69035c81d7](https://github.com/torvalds/linux/commit/f69035c81d7), December 29, 2026.
- Seen by the authors on an Ampere Altra Max (ARM64) with threaded NAPI and a qdisc on the veth.

## The four values that matter

| Name in the source | Meaning | Start value |
|---|---|---|
| `xdp_ring` | packets waiting, 256 slots | 0 packets |
| `rx_notify_masked` | true = the receiver has been told, senders skip the wake-up | false |
| `NAPI_STATE_SCHED` | 1 = somebody owns the receive work | 0 |
| `NAPI_STATE_SCHED_THREADED` | 1 = the receiver thread should run now | 0 |

## The code before the fix

```c
/* sender, processor A */
if (!READ_ONCE(rq->rx_notify_masked) &&
    napi_schedule_prep(&rq->xdp_napi)) {        /* SCHED: 0 -> 1, full barrier */
        WRITE_ONCE(rq->rx_notify_masked, true); /* write 1 */
        __napi_schedule(&rq->xdp_napi);         /* write 2: SCHED_THREADED = 1 */
}

/* receiver thread, processor B, at the end of a poll */
if (done < budget && napi_complete_done(napi, done)) {  /* both SCHED bits -> 0 */
        smp_store_mb(rq->rx_notify_masked, false);
        if (unlikely(!__ptr_ring_empty(&rq->xdp_ring)))
                /* schedule again */;
}
```

Write 1 and write 2 go to different addresses. Write 2 is `set_bit()`, which returns nothing, and `Documentation/atomic_bitops.txt` says such operations are unordered. ARM64 may therefore show write 2 to processor B before write 1.

## One run that gets stuck

The receiver thread is awake on processor B. It has just finished earlier work and is checking its bit again.

| Step | Processor | What happens | Packets in ring | `rx_notify_masked` in memory | `SCHED_THREADED` |
|---:|---|---|---:|---|---:|
| 1 | A | puts packet 1 in the ring | 1 | false | 0 |
| 2 | A | reads false, claims the work (`SCHED` = 1) | 1 | false | 0 |
| 3 | A | writes true, not visible outside A yet | 1 | false | 0 |
| 4 | A | sets the thread bit, visible at once | 1 | false | 1 |
| 5 | B | sees the bit, takes packet 1 | 0 | false | 1 |
| 6 | B | finishes, clears both bits | 0 | false | 0 |
| 7 | B | writes false, ring is empty, goes to sleep | 0 | false | 0 |
| 8 | A | the write from step 3 becomes visible | 0 | **true** | 0 |
| 9 | A | puts packet 2, reads true, skips the wake-up | 1 | true | 0 |
| 10 | A | packets 3 to 257 do the same | 256 | true | 0 |
| 11 | A | packet 258 has no slot | 256 | true | 0 |

After step 8 the mark returns to false only at the end of a receiver poll, or when the device is taken down. A sender starts a poll only if it reads false. So neither happens in normal running (busy polling off). With a qdisc the transmit queue stays stopped. Without one every later packet is dropped.

## Why the wake-up call does not save it

`____napi_schedule()` calls `wake_up_process()` after `set_bit()`, and that call contains barriers. They run after the bit is already visible. A thread that is already awake reads the bit with `test_bit()` and never waits for the wake-up call.

## The fix

```c
WRITE_ONCE(rq->rx_notify_masked, true);
smp_wmb();                      /* write 1 is visible before write 2 */
__napi_schedule(&rq->xdp_napi);
```

Step 4 can no longer happen before step 8. The receiver's `false` in step 7 is then always the later value.

On x86-64 two writes from one processor already become visible in order, so `smp_wmb()` only stops the compiler from swapping them. An x86-64 laptop cannot show this failure.

## How the gap was opened

The v5.17 change fixed a different race, between two senders. It moved `napi_schedule_prep()` in front of the write to the mark. That was right for the two senders. It also moved the full barrier inside `napi_schedule_prep()` to before the write, so nothing was left between the write and the thread bit.

Each half looks correct when read alone: the sender claims before it marks, and the receiver clears before it rechecks the ring.

## What to know before reading this code

1. An atomic operation that returns no value gives no ordering. `set_bit()` is one, `test_and_set_bit()` is not.
2. A barrier orders what is before it against what is after it. Moving a line across it changes what it covers.
3. When two processors write the same address, the last write to land wins, even if it was issued first.
4. A wake-up call orders things only for a thread that was asleep.
5. When a line moves to fix one pair of processors, every other pair that reads the same value needs checking again.

## Where this fits in this repository

- `virtual-networking/tun-backpressure-race` covers the other shape: each side writes one value and then reads the other's, and needs a full barrier.
- `advanced-networking/runtime-investigations/diagrams/03-publish-order.svg` shows the shape on this page: write data, then write the signal. No exercise uses it yet.
- [virtio-net-lead.md](virtio-net-lead.md) follows the same two writes in `virtio_net`. It is an open lead, not a proven bug.

## Check it

`python3 write_order_search.py` tries every order in which each processor's writes can become visible.

```
veth before the fix: 23 states, stuck = yes
veth with the fix: 13 states, stuck = no
```

The script is a small model, not the kernel's memory checker. It reorders writes and never reads. The fix's authors ran herd7 with the kernel's memory model and with the ARM64 model, and report the stuck state without the barrier and never with it.

## Exercises

1. Swap steps 7 and 8. What is the mark at the end, and does packet 2 wake the receiver?
2. The receiver thread is asleep at step 4. Which later step can no longer come before the mark is visible, and why?
3. Put `smp_wmb()` before the write of true instead of after it. Fill in the table again.
4. The ring holds 256 packets and one more arrives. What differs with and without a qdisc?
5. [homework/](homework/) measures the late write on x86-64: fill [worksheet.md](homework/worksheet.md) by hand, then the three TODO blocks in [veth_order.cpp](homework/veth_order.cpp). It compiles before you fill them.
6. [homework/veth_order_arm.cpp](homework/veth_order_arm.cpp) is the same exercise for an ARM phone or tablet. Not yet run on ARM.

## Limits

Nothing here was run on ARM64 hardware. The table is one possible order, worked out from the source and the commit message.
