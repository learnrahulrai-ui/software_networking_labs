# Recent networking investigations

This index separates source facts, run observations, arithmetic, and unfinished work. Existing TUN backpressure material remains in virtual-networking/tun-backpressure-race; this directory adds the packet-accounting and parser work without duplicating that lab.

- [WARP packet accounting](WARP-AND-ACCOUNTING.md)
- [Packet parsing, pktlab, and 802.11](PACKET-PARSER-AND-DRIVER.md)

## Done

- Existing TUN stop/wake lab: worksheet, five TODOs, seven deterministic schedules, pinned source audit, and build verification.
- v6.14 TUN baseline: separate net_device_ops and file_operations paths; appended to the existing source audit.
- Existing HTTP-processing source: reviewed for caplen bounds, protocol dispatch, IPv4 fragmentation, TCP header length, and const packet-buffer writes.
- pktlab.c: ten-TODO kernel driver starter added.
- packet_parse_exercise.c: userspace C parser worksheet with twelve test cases added.
- WARP: counter-only and paired-PCAP observations recorded with their provenance.
- 802.11: original exposed-terminal paper opened and numerical simulation values recorded.

## Pending

- Build pktlab against the exact target kernel 6.14.0-37-generic.
- Do not load pktlab until all ten TODOs are complete and ownership tests pass.
- Add the original pair_packets.py, both PCAP files, capture commands, and hashes. Current pairing values are conversation-reported, not independently reproduced.
- Save the exact ip rule and route-table output before treating the reported WARP mark/table values as verified.
- Complete the 802.11 exercise from its original problem statement. The paper note is evidence, not a completed exercise.
- Implement packet parsing only after each worksheet test is derived; the starter intentionally returns false.

## Evidence labels

SOURCE-VERIFIED = checked against pinned source or primary specification.
MEASURED-REPORTED = reported from a run; raw capture/log is not in this repository.
DERIVED = arithmetic from displayed values.
PENDING = not verified or not implemented.

Do not promote MEASURED-REPORTED or DERIVED to SOURCE-VERIFIED.


## Diagrams

- [01-two-entry-paths.svg](diagrams/01-two-entry-paths.svg)
- [02-ring-slots.svg](diagrams/02-ring-slots.svg)
- [03-publish-order.svg](diagrams/03-publish-order.svg)
- [04-stop-wake-race.svg](diagrams/04-stop-wake-race.svg)
- [05-poll-read.svg](diagrams/05-poll-read.svg)
- [06-warp-inner-outer.svg](diagrams/06-warp-inner-outer.svg)
- [07-counter-double-count.svg](diagrams/07-counter-double-count.svg)
- [08-pcap-layout.svg](diagrams/08-pcap-layout.svg)
- [09-protocol-dispatch.svg](diagrams/09-protocol-dispatch.svg)
- [10-exposed-hidden.svg](diagrams/10-exposed-hidden.svg)
