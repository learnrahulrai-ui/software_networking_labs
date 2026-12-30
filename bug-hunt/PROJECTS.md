# Projects that work upstream first, in C, C++ or assembly

Counted Dec 30, 2026 from each project's GitHub copy: changes without merges since Nov 30, and the people who wrote them.
"Files" are source files outside tests. AI rules are a short reading of each project's own files that day. Open them again
before you send anything, because they change.

## C

| Project | Changes | People | Files | AI rule |
|---|---|---|---|---|
| Linux kernel | not counted here | | | Assisted-by tag. An AI never adds Signed-off-by |
| systemd | not counted here | | 2,014 | allowed |
| FFmpeg | 1,788 | 106 | 3,426 C, 421 assembly | none written. Send on its own site or mailing list, not GitHub |
| FRR | 481 | 58 | 771 | none found |
| curl | 455 | 85 | 473 | prove that an AI's find is real before you report it |
| HAProxy | 316 | 27 | 297 | none found |
| OpenSSL | 267 | 63 | 1,355 | name the agent and model, and sign its contributor agreement |
| nvme-cli | 166 | 20 | 427 | AI help is fine and optional |
| strace | 139 | 9 | 647 | a line in the commit for AI help |
| Open vSwitch | 95 | 20 | 270 | allowed, no need to say so |
| util-linux | 62 | 16 | 466 | no AI as co-author |
| mdadm | 43 | 8 | 46 | not checked |
| crun | not counted here | | 64 | understand and test the change first |
| OpenZFS | not counted here | | 487 | none found |
| PostgreSQL | not counted here | | 1,554 | none found |

## C++

| Project | Changes | People | Files | AI rule |
|---|---|---|---|---|
| ClickHouse | 13,197 | 300 | 6,654 | welcome, no need to say so |
| Envoy | 522 | 131 | 2,314 | say so in the pull request, and understand it all |
| Seastar | 107 | 14 | 273 | none found |
| MariaDB | 95 | 31 | 921 C++, 668 C | none found |
| RocksDB | 183 | not counted | 764 | none found |
| LLVM | not counted here | | | say so, and write the description yourself |

## Mirrors: does the company listen on GitHub?

- RocksDB (Meta): 183 changes, all with an internal review number. 157 of them came through a GitHub pull request.
- folly (Meta): 551 changes, all with an internal review number. 11 came through a GitHub pull request.

## Who works where in the kernel

Changes since July 1, 2026, by the company in the writer's mail address. Many people use a private or kernel.org address, so
these are lower limits.

| Company | Where |
|---|---|
| Google | KVM on x86 246, network core 102, TCP/IPv4 101 |
| AWS | Nitro Enclaves 55, KVM on x86 29, its network card for clusters 25 |
| Meta | its network driver 46. It says that BPF, cgroup v2, Btrfs and sched_ext run its servers |
| Cloudflare | veth 8, network core 6 |
| Alibaba | ocfs2 76, NVMe target 31 |
| ByteDance | huge pages 26 |
| Microsoft | network driver 32, remote memory 25, Hyper-V |
