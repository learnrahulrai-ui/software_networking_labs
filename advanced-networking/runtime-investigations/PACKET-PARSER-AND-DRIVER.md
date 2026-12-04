# Packet parsing, pktlab, and 802.11 exposed terminals

## Existing HTTP-processing source audit

The repository's HTTP-processing/solution.c contains these concrete defects or limits:

- main declares res but assigns to result; result is undeclared.
- Ethernet, IPv4, and transport fields are read before the captured length is checked.
- The network header is assumed to begin at byte 14; VLAN tags change that offset.
- IPv4 IHL is read but not validated against the minimum header length and captured bytes.
- IPv4 fragmentation is not handled. A non-first fragment does not contain the TCP/UDP header at the expected offset.
- The code forms a TCP header pointer and reads its data-offset byte before the application parser has proved that the protocol is TCP. For UDP, that byte is unrelated payload; for short captures, it can be outside captured data.
- The libpcap callback supplies a const packet pointer. Casting it and writing NUL bytes into the captured packet is not a valid parsing method.
- Host-header and CRLF scans need bounds checks before every byte read, including look-ahead bytes.
- The source itself notes that HTTP data split across packets is not handled. TCP stream reassembly is a separate task.

## Protocol facts

IPv4 source and destination addresses do not identify the transport protocol.

- Protocol 6 = TCP.
- Protocol 17 = UDP.
- Protocol 1 = ICMP.

TCP and UDP have source/destination ports. ICMP does not have TCP/UDP ports.

For untagged Ethernet:

- Ethernet header = 14 bytes.
- Minimum IPv4 header = 20 bytes.
- UDP header = 8 bytes.
- IPv4 IHL = low four bits of the first IPv4 byte × 4.
- IPv4 total length includes the IPv4 header.
- TCP data offset = high four bits of the TCP offset byte × 4.
- Captured length is the number of bytes available in the capture buffer. Original length is the reported packet length. Bounds checks use captured length.

Primary specifications:

- [RFC 791 — Internet Protocol](https://www.rfc-editor.org/rfc/rfc791)
- [RFC 768 — User Datagram Protocol](https://www.rfc-editor.org/rfc/rfc768)
- [RFC 793 — Transmission Control Protocol](https://www.rfc-editor.org/rfc/rfc793)
- [libpcap packet header definitions](https://github.com/the-tcpdump-group/libpcap/blob/master/pcap/pcap.h)

## pktlab.c driver exercise

The added starter preserves ten TODOs. It models a software packet sink, not a physical NIC, WARP driver, DMA engine, or hardware completion engine.

1. Create an observer skb reference.
2. Insert a job into a bounded FIFO.
3. Remove the oldest job and clear its slot.
4. Validate and decode an Ethernet/IPv4/UDP skb.
5. Compare the complete directional flow key.
6. Find an existing flow before choosing an empty slot.
7. Update packet, byte, first-time, and last-time fields.
8. Complete one TX job exactly once.
9. Clear a pointer and release its skb reference exactly once.
10. Expire one flow, copy its record, then clear the table slot.

### Fixed fixture

900-byte Ethernet frame − 14-byte Ethernet header = 886-byte IPv4 packet.

886 − 20-byte IPv4 header − 8-byte UDP header = 858-byte UDP payload.

The flow counter uses IPv4 total length 886. The software TX completion counter uses Ethernet skb length 900. These are different byte definitions; the difference is 14 bytes for this untagged frame.

The job FIFO has 4 slots: {0,1,2,3}. The wrap test starts head=3 and tail=3. Four inserts fill the queue; a fifth insert must fail without changing the queue.

The flow table has 2 entries. The two test keys differ only in source port 53000 versus 53001. A third distinct key tests table exhaustion. Existing-key lookup must happen before empty-slot selection; otherwise an existing flow in slot 1 can be duplicated in empty slot 0.

The totals test starts at 1,296,059 packets and 861,512,941 bytes. A 900-byte job completes once; a duplicate completion must not add it again; a 100-byte job completes once. Expected totals are 1,296,061 packets and 861,513,941 bytes.

The expiry test uses last=30 ms and idle=1,000 ms. At 1,029 ms the flow is not expired. At 1,030 ms it is expired. A timestamp of 0 is valid; packet count, not timestamp value, identifies the first packet.

### Ownership and context checks

- ndo_start_xmit cannot sleep; observer allocation must use an allocation mode valid in that context.
- skb_clone creates a new skb metadata object that shares packet data. Releasing one skb reference does not make the shared data unavailable while the other clone remains alive.
- NETDEV_TX_OK means the driver accepted or consumed skb ownership. The worker must release the skb later.
- The worker may sleep; the xmit callback may not.
- The flow table is worker-owned in this exercise; queue state and TX totals use the shared lock.
- pktlab runs tests during module initialization even when live=0. Do not load the unfinished starter: the tests allocate skb objects and incomplete reference handling can leak them.

Build verification: pktlab.c compiled against 6.12.107 headers in the validation environment. The module was not loaded. The requested 6.14.0-37-generic build remains unverified.

## 802.11 exposed-terminal source note

Mittal and Belding, RTSS/CTSS: Mitigation of Exposed Terminals in Static 802.11-Based Mesh Networks (2006), define exposed transmitters as nodes within carrier-sense range that defer even though their transmissions do not mutually interfere. Hidden transmitters are outside carrier-sense range but simultaneous transmissions interfere at one or both receivers.

The paper reports a 5×5 grid of 25 nodes with 150 m spacing. Its transmission ranges are 370 m at 2 Mbps and 283 m at 11 Mbps. Its carrier-sense table maps thresholds −99, −97, −95, −93, −91, −89 dBm to ranges 712, 634, 565, 504, 449, 400 m. It tested 37,476 link pairs at 2 Mbps and 8,688 at 11 Mbps.

The paper first selects links with at least 95% delivery probability alone, then tests link pairs simultaneously with carrier sense disabled. Exposed pairs are within carrier-sense range and both retain at least 95% of their individual delivery probability. Hidden pairs are outside carrier-sense range and at least one link falls below 5%.

The RTSS/CTSS proposal is a research design for static mesh networks and requires PHY-layer changes. It is not a feature that can be assumed on ordinary 802.11 hardware.

Source: [UCSB paper PDF](https://ebelding.cs.ucsb.edu/sites/default/files/publications/wimesh06.pdf), Figure 1 and Sections 1, 3, 4.1, and 4.2.

The user's 802.11 exercise remains open: its original problem statement and required numerical derivation are not yet in the repository.
