# WARP packet path and byte accounting

## Observation points

One logical transfer can appear at two different network layers:

application payload → inner IP packet → virtual tunnel interface → tunnel encapsulation → outer UDP/IP packet → physical interface.

The virtual and physical interfaces do not count the same byte representation. Adding both RX counters does not produce unique application bytes.

## Counter-only run

The reported curl response body was 5,000,000 bytes. The recorded RX counter deltas were:

| Observation | RX byte delta |
|---|---:|
| CloudflareWARP | 5,224,742 |
| enp2s0 | 5,624,141 |
| enp2s0 − CloudflareWARP | 399,399 |

5,624,141 − 5,224,742 = 399,399.

The 399,399-byte difference was not proof of tunnel overhead. Interface counters cover the measurement interval and can include other traffic. The curl body is application payload, not total IP, UDP, tunnel, Ethernet, or interface-counter bytes.

## Paired-capture run

The later run captured both interfaces during one download. The parser read classic PCAP records:

- 24-byte global file header.
- 16-byte per-packet record header.
- Record fields: seconds, microseconds, captured length, original/wire length.
- Captured packet bytes follow the record header.
- IPv4 total length: bytes 2–3 of the IPv4 header.
- IPv4 source: bytes 12–15.
- IPv4 destination: bytes 16–19.

For each CloudflareWARP received packet, the reported matcher searched backward up to 2,000 microseconds for an enp2s0 received packet from 162.159.198.2. That endpoint and time window are run-specific observations, not permanent Cloudflare constants.

Conversation-reported values:

| Measure | Value |
|---|---:|
| CloudflareWARP received packets | 4,599 |
| Candidate outer partners | 4,593 |
| Unmatched CloudflareWARP packets | 6 |
| enp2s0 packets from the endpoint | 5,318 |
| Unmatched endpoint packets | 725 |
| CloudflareWARP RX byte delta | 5,254,761 |
| enp2s0 RX byte delta | 5,712,989 |
| Byte-delta difference | 458,228 |

Checks: 4,593 + 6 = 4,599; 4,593 + 725 = 5,318; 5,712,989 − 5,254,761 = 458,228.

These are MEASURED-REPORTED values. The raw PCAPs and original pair_packets.py are not in the repository, so this commit does not claim to reproduce or independently verify the counts.

## What a match proves

A timestamp and endpoint-source match identifies a candidate pair. It does not, by itself, prove packet identity. A strict matcher must prevent reuse of one physical record, preserve direction, compare all available identifying fields, and report ambiguous candidates, duplicates, retransmissions, and unmatched records.

A 2,000-microsecond search window is a matching rule, not a protocol guarantee. Capture scheduling, timestamp resolution, batching, and unrelated packets can affect candidates.

## Header arithmetic

For a basic IPv4/UDP outer header with no IPv4 options:

20-byte IPv4 header + 8-byte UDP header = 28 bytes.

This is a header-size calculation, not proof that 28 bytes explains the measured counter difference. Other tunnel headers, Ethernet accounting, unrelated packets, and unmatched packets require separate evidence.

## Routing note

An earlier session reported packet mark 0x100cf and lookup table 65743. These are configuration observations, not universal WARP constants. The exact ip rule and route-table output is not stored here; treat these values as session-reported, not independently verified.

A packet mark is an input to Linux policy routing. It does not itself encrypt a packet or identify an application. Route selection follows the active rules and route tables.

## Required artifacts for reproduction

- Original capture command lines for both interfaces.
- Both PCAP files and SHA-256 hashes.
- Original pair_packets.py.
- Capture link type and timestamp resolution.
- Captured length versus original length for every record.
- A match table in which one physical record is used at most once.
- Per-pair inner and outer lengths, plus unmatched-byte totals.

Until those artifacts are committed, keep the pairing counts labelled MEASURED-REPORTED and the remaining byte difference unresolved.
