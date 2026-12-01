# Primary evidence: kernel networking failure cases

## Conntrack insertion race and a misleading regression test

[2016 original patch](https://www.mail-archive.com/netdev@vger.kernel.org/msg109896.html) → [2025 regression](https://lists.openwall.net/netdev/2025/07/17/157) → [2025 v2 correction](https://lists.openwall.net/netdev/2025/07/21/246) → [2025 acceptance](https://lists.openwall.net/netdev/2025/07/23/15) → [2026 generic handler proposal](https://lists.openwall.net/netdev/2026/01/20/253).

Verified observations: the original patch concerns concurrent insertion for connectionless traffic. The July 17 test uses 128 parallel identical UDP packets. The revised test reports that the prior counter query used the wrong namespace and that CPU count, scheduling and configuration affect reproducibility. Acceptance message identifies dca56cc8b5c3. The 2026 proposal reports an uncovered case for connectionless encapsulated traffic; acceptance was not checked. These are separate evidence points; they do not prove the same failure on every kernel version.

Exercise: in a disposable VM, reproduce the historical test environment, record actual namespace and counter values, distinguish not-exercised from failure and pass, and compare the test before/after the accepted correction. No solution supplied. Do not run against external hosts.

## Shared packet buffers

[AF_XDP documentation](https://docs.kernel.org/networking/af_xdp.html) describes FILL, RX, TX and COMPLETION ownership. A completion permits reuse; it is not a delivery guarantee. [PACKET_MMAP documentation](https://docs.kernel.org/networking/packet_mmap.html) and [psock_tpacket.c](https://github.com/torvalds/linux/blob/master/tools/testing/selftests/net/psock_tpacket.c) expose a separate packet socket ring mechanism. The selftest checks status before handing ownership back. Compare mechanisms without conflating them.

[MSG_ZEROCOPY contract](https://docs.kernel.org/networking/msg_zerocopy.html) describes completion notification and potential copy fallback; [msg_zerocopy.c](https://github.com/torvalds/linux/blob/master/tools/testing/selftests/net/msg_zerocopy.c) is a kernel selftest. The notification counts successful flagged calls, not the number of bytes. Exercise: create a lifetime ledger from recorded events, with wrapping, partial sends and deferred completion. Do not reuse uncompleted storage.

## Verification limits
Linux master source links move over time; pin the commit before reproducing. No kernel tests or benchmarks were executed during this collection. These are source and mailing-list traces, not claims of lab completion. Use [netdev's testing requirements](https://kernel.org/doc/html/latest/process/maintainer-netdev.html).
