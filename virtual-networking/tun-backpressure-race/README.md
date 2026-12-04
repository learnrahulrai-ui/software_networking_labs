# TUN/TAP stop-wake race and ring backpressure lab

This is a paper-first exercise and an incomplete kernel-module model of the TUN/TAP transmit-ring stop/wake path. It focuses on the non-trivial failure in which the producer stops a network queue while the consumer frees ring space, but both sides miss the other side's state change; without the paired ordering and recheck, the queue can remain stopped even though space is available.

The source of the behaviour studied here is the pinned Linux commit [d00c7369ef24ac8e0383de0fd8ef3384de20bcfa](https://github.com/torvalds/linux/commit/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa). The commit message explicitly describes the producer/consumer wake-stop race and the paired barriers that prevent the both-sides-miss outcome. This is a newer opt-in IFF_BACKPRESSURE implementation, not a claim that the same feature or bug exists in every TUN driver version.

## Files

- worksheet.pdf — five-page A4 landscape print copy; arrows and checks use ASCII-safe forms.
- worksheet.md — editable Unicode text, 76 paper exercises; failure predictions F1–F17 are at the end.
- tun_race_lab.c — kernel-module starter with five TODOs and seven deterministic event schedules.
- Makefile — external-module build file.
- source-audit.md — pinned source locations, derived behaviour, and version boundary.
- build-verification.md — exact build environment and limits of verification.

## Work order

1. Print worksheet.pdf, or print worksheet.md from GitHub; complete items 1–58 in order. The Markdown file preserves the Unicode symbols.
2. Complete failure predictions F1–F17, items 59–76, at the end. Do not treat the model as a measurement of the running kernel.
3. Fill TODO 1–5 in tun_race_lab.c. The comments map each TODO to worksheet items.
4. Build against the intended kernel headers, for example:

       make KDIR=/lib/modules/$(uname -r)/build

5. Review every TODO and the generated trace before considering any module load.

## TODO map

| TODO | Work | Worksheet |
|---|---|---|
| 1 | Ring consume, deferred slot clearing, head/tail wrap | 27–36 |
| 2 | Producer full check and stop decision | 43–46 |
| 3 | Separate observations used to model interleaving | 14–25 |
| 4 | Producer-side post-stop recheck and wake | 45–46 |
| 5 | Consumer guards, wake credit, half-ring/empty rule | 37–40, 47–51 |

The seven trial schedules cover the lost-wake ordering, threshold wake, producer recheck, empty-ring override, shutdown guard, queue-owner guard, and batched ring clearing.

## Safety and scope

The starter is deliberately incomplete: TODO functions return -EOPNOTSUPP. It does not create a net_device, open a TUN/TAP device, change routes, inject packets, or control real CPU scheduling. Packet IDs are synthetic nonzero integers, not kernel pointers; 0x100-style addresses in the worksheet are symbolic. The event replay is deterministic and cannot reproduce weak-memory execution or prove a hardware barrier implementation.

The module's module_init runs the model schedules and writes kernel log messages after the TODOs are implemented. A successful build is not a reason to load it. Do not load it on a production host or treat it as a replacement TUN driver.

## Version boundary

The worksheet pins the newer implementation commit above. Upstream Linux v6.14 does not contain IFF_BACKPRESSURE or the __tun_wake_queue() implementation. Upstream v6.14 does contain ptr_ring batched slot clearing, but the code layout and line numbers differ. A distribution kernel may carry backports; that must be checked against its exact source package before drawing conclusions about an installed kernel.
