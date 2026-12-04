# Source audit: TUN/TAP stop-wake race

All line numbers below refer to Linux commit d00c7369ef24ac8e0383de0fd8ef3384de20bcfa, not to an arbitrary current checkout.

## The concrete failure

The commit message states that __tun_wake_queue() races with the producer while stopping/waking the netdev queue, and that the race can leave the queue stalled. The forbidden outcome is:

    CPU0 producer                         CPU1 consumer
    ----------------                      ----------------
    netif_tx_stop_queue()                 clear ring slot
    smp_mb__after_atomic()                smp_mb()
    check ring: still full                check queue: not stopped
    no wake                               no wake

The two CPUs must not both observe the old state. The producer-side smp_mb__after_atomic() is paired with the consumer-side smp_mb(). The commit message explains the store-buffering argument: both full barriers prevent the producer from seeing a full ring while the consumer simultaneously fails to see the stopped queue.

Primary source: [commit and full commit message](https://github.com/torvalds/linux/commit/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa). The matching [store-buffering recipe](https://github.com/torvalds/linux/blob/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa/tools/memory-model/Documentation/recipes.txt#L475-L499) states that omitting either full barrier permits both reads to return 0, while both barriers prevent that outcome.

## Producer path

Source: [drivers/net/tun.c](https://github.com/torvalds/linux/blob/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa/drivers/net/tun.c), lines 1122–1136.

- 1124: acquire tfile->tx_ring.producer_lock.
- 1125: attempt __ptr_ring_produce().
- 1127–1129: stop logic is enabled only when IFF_BACKPRESSURE is set, the device is running, a qdisc exists, and the ring check reports -ENOSPC.
- 1130: stop the netdev TX queue.
- 1131–1132: execute smp_mb__after_atomic().
- 1133–1134: recheck ring space; wake the queue if space appeared.
- 1136: release producer_lock.

The recheck is part of the same producer critical section. The consumer can still run because it uses a different lock.

## Consumer path

Source: [drivers/net/tun.c](https://github.com/torvalds/linux/blob/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa/drivers/net/tun.c), lines 2198–2242.

- 2205: __tun_wake_queue() asserts that consumer_lock is held.
- 2207–2215: return unless backpressure is enabled, the device is running, and this tun_file still owns the queue slot.
- 2221: execute smp_mb() before reading the stopped state.
- 2222–2228: if stopped, add the consumed count; wake when cons_cnt >= tx_ring.size / 2 or the ring is empty; reset cons_cnt after waking.
- 2236–2242: tun_ring_consume() holds consumer_lock, consumes one pointer, calls the wake helper only for a non-NULL pointer, then unlocks.

producer_lock and consumer_lock protect different sides. They do not provide cross-side mutual exclusion. The paired barriers address the stop/wake ordering race.

## Ring slot reuse is not the same as packet consumption

Source: [include/linux/ptr_ring.h](https://github.com/torvalds/linux/blob/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa/include/linux/ptr_ring.h).

- 99–117: __ptr_ring_check_produce() returns 0 for a free producer slot, -ENOSPC for an occupied slot, and -EINVAL when the ring size is zero.
- 271–321: __ptr_ring_discard_one() advances the consumer head and clears a group of slots when the batch threshold is reached or the ring end is reached.
- 323–335: __ptr_ring_consume() peeks the pointer and advances/discards only when the pointer is non-NULL.
- 506–517: batch = 2 * SMP_CACHE_BYTES / sizeof(pointer); the batch is clamped to 1 when it is zero or greater than size / 2.

For the worksheet's stated model values SMP_CACHE_BYTES=64 and sizeof(pointer)=8, raw batch is 2*64/8=16. A 4-slot ring clamps this to 1 because 16 > floor(4/2). A 64-slot ring keeps batch 16 because 16 <= floor(64/2)=32. Thus, after 15 consumes in the 64-slot example, logical unread count has fallen by 15 but the first 15 slots have not yet been cleared; after the 16th consume, the batch is cleared. These are model calculations, not a claim about the cache-line constant in every build.

## Important non-bugs and guards

- The producer recheck does not reset cons_cnt: the commit message says the producer holds only producer_lock, while consumer_lock protects cons_cnt; stale credit is accepted as best-effort and corrected by the next drain.
- The consumer wake helper returns when the feature flag is absent, the device is down, or the tun_file is no longer the owner of the queue slot.
- A NULL consume does not call the wake helper and must not add one unit of consumed credit.
- The threshold condition is cons_cnt >= size/2 or ring_empty, not threshold alone.
- The qdisc guard is material: this backpressure path is disabled when there is no qdisc.
- The commit explains why the feature is opt-in: an earlier unconditional version caused a throughput regression in an IPv6 multicast test, so the implementation is gated by IFF_BACKPRESSURE.

## Upstream v6.14 comparison

- [v6.14 drivers/net/tun.c](https://github.com/torvalds/linux/blob/v6.14/drivers/net/tun.c) has no IFF_BACKPRESSURE, no __tun_wake_queue(), and no corresponding producer stop/recheck sequence.
- [v6.14 include/uapi/linux/if_tun.h](https://github.com/torvalds/linux/blob/v6.14/include/uapi/linux/if_tun.h) has no IFF_BACKPRESSURE definition.
- [v6.14 include/linux/ptr_ring.h](https://github.com/torvalds/linux/blob/v6.14/include/linux/ptr_ring.h) does contain batched slot clearing, with different code layout and line numbers.

Therefore the newer TUN stop/wake race is not evidence of a defect in upstream v6.14. A vendor kernel may carry backports; its exact source package must be inspected before asserting that the feature or race is present.


## v6.14 baseline: the two TUN entry tables

This section is checked against [upstream Linux v6.14 drivers/net/tun.c](https://github.com/torvalds/linux/blob/v6.14/drivers/net/tun.c), not the newer IFF_BACKPRESSURE commit pinned above.

- tun_netdev_ops.ndo_start_xmit points to tun_net_xmit(). This is the network-device transmit entry.
- tun_fops.read_iter points to tun_chr_read_iter().
- tun_fops.write_iter points to tun_chr_write_iter().
- tun_fops.poll points to tun_chr_poll().
- These are two distinct operation tables: the network stack calls the net_device callback; a process using the TUN file descriptor calls the file callbacks.
- tun_net_xmit() publishes the skb into the selected tun_file tx_ring with ptr_ring_produce(). In this v6.14 path, a full ring follows the drop path; it does not use the later IFF_BACKPRESSURE stop/recheck logic.
- tun_chr_read_iter() consumes queued packets and copies packet bytes to userspace. tun_chr_poll() registers the wait queue and checks readiness; poll/epoll does not transfer packet bytes.
- tun_chr_write_iter() enters tun_get_user(). The receive-side delivery can use batched/NAPI paths or the netif_rx() fallback, depending on the active configuration. Do not state that every write calls netif_rx() directly.
- The v6.14 source therefore has the two directions: network stack → TUN file reader, and TUN file writer → network receive path.

This baseline is why the newer stop/wake race lab must not be presented as proof that upstream v6.14 has IFF_BACKPRESSURE. A vendor kernel requires its exact source package or backport list to establish that feature.
