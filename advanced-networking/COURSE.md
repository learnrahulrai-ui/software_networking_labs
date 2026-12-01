# Hardest-only Linux networking course

Custom research exercises, not verbatim IIT assignments. Do not implement the solution before deriving the failure conditions. Use a disposable KVM Linux guest, virtual Ethernet pairs, and network namespaces. No physical high-speed NIC is required for functional work; native NIC DMA and AF_XDP zero-copy hardware performance cannot be inferred from virtual tests.

For every assignment: specify ownership and invariants, implement in C/C++, construct deterministic regression tests, inject failures, run concurrent stress, measure throughput and latency, document limitations. No elementary or medium-difficulty exercises.

## 1. Concurrent stateful Netfilter firewall
Implement connection tracking, expiry, atomic policy replacement and safe module teardown. Test 10,000 connections, 1,000 policy replacements and 100 load/unload cycles. Detect stale state, use-after-free, lost references and policy inconsistencies. Sources: Cornell CS5413; Bucharest kernel labs; conntrack regression.

## 2. Application-aware multicore packet steering
Distribute flows among six cores using application state. Migrate overloaded workers without violating per-flow ordering. Compare throughput, cache misses, imbalance and reordering. Source: IITB AppSteer.

## 3. Shared-memory packet pipeline
AF_XDP firewall, classifier and forwarder; avoid extra payload copies between stages. Prove exclusive buffer ownership and safe reclamation. Inject consumer stalls, buffer exhaustion and process death. Source: IITB FLASH. Copy-mode functional experiments are acceptable without a supported NIC; do not label them native zero-copy.

## 4. Adaptive packet buffer allocator
Keep recently used buffers cache-resident and adapt to bursts. Measure cache misses, drops, allocator memory and recovery. Source: Toasty; Linux page pool.

## 5. TCP congestion control
Implement an algorithm in kernel C or BPF struct_ops. Compare CUBIC under varied RTT, loss and competing flows using network namespaces and traffic control. Test retransmissions, fairness, throughput and recovery. Sources: Linux selftests and packetdrill.

## 6. Container networking subsystem
Implement namespace-aware routing, NAT, connection tracking and isolation. Test overlapping addresses, destruction while packets remain in flight and expiry. Source: IITB CS695 assignment 3.

## 7. Upstream kernel regression and backport
Reproduce a real Netfilter concurrency regression on the affected kernel; derive the failure independently, patch, regression-test and backport. Run KASAN, lockdep and other appropriate checks in a VM. Source: upstream patch links in the index.

## Exam order
Wisconsin PhD quals; Georgia Tech networking qualifier; Stanford historical comprehensive exams; ETH advanced networking; NYU graduate networking; Cambridge Network Performance. Use IITB CS744 concurrency and networking performance papers for relevant hard questions. Other archives are supplementary, not guaranteed hard in their entirety.

Test targets are proposed, not validated on hardware. Record kernel version, configuration, CPU allocation, workload and observed results. Never load an untested kernel module on the host.
