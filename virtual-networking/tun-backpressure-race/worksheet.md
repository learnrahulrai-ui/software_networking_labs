1. 4 slots = {0,1,2,3}; 4 packets = {11,22,33,44}; 0 = NULL; 0 = TX running; 1 = TX stopped; CPU0 = insert; CPU1 = remove.
   Model 1–13: each consume clears one slot; stopped TX + 1 freed slot → wake; no batching/threshold.
2. 4 occupied / 4 total → available=4-4=____; 1 pending packet=55; 4+1=____; capacity exceeded? ____.
   tx_ring         qdisc (packets awaiting TX)
   +---+----+      +----+
   | 0 | 11 |      | 55 | → TX=0 → CPU0 → tx_ring
   | 1 | 22 |      +----+
   | 2 | 33 |                CPU1 → read(35) → remove 11
   | 3 | 44 |                      ↑
   +---+----+                      |
   producer=0; consumer_head=0; consumer_tail=0
3. 0x100=slot 0; 8=pointer stride (model); 0x100+8=____; 0x100+2×8=____; 0x100+3×8=____.
4. 11,22,33,44 = packet IDs, not addresses; 0x100... = symbolic addresses, not laptop measurements.
5. CPU0 observes slot[0]=11 → 11≠0 → full=____; CPU0 pauses before TX=1; snapshot TX=____.
6. CPU1 removes 11; batch=1 (clear each consumed slot) → slot[0]=0; head=(0+1)%4=____; occupied=4-1=____.
7. CPU1 reads TX=0 → TX==1? ____ → wake calls=____; CPU0 resumes → TX=1; no producer recheck.
8. Draw: [0,22,33,44] → free=____; TX=____; pending 55 → permitted? ____; progress without another action? ____.
9. Reverse the order: [11,22,33,44],TX=0 → CPU0 stop → CPU1 remove 11 → CPU1 reads TX=____ → wake? ____.
10. Compare 5–8 versus 9: same inputs, different order → final (free,TX)=(____,____) vs (____,____).
11. 2 sequences → model acceptance test: TX=0 ∧ slot[producer]=0 → accept? ____; otherwise ____.
12. 4 slots, 1 removal, 1 pending: conservation 4+1=3+____+____ (ring + removed + pending); verify ____.
13. 0x100... symbolic; 4-slot, batch=1, immediate-wake model; no real TUN configuration assumed; 5–10 ≠ actual threshold policy.
---
14. 2 shared cells: X=TX stopped (0/1); Y=slot reusable (0/1); initial (X,Y)=(0,0); CPU0 writes X=1; CPU1 writes Y=1.
   +-------------------+               +-------------------+
   | CPU0              |               | CPU1              |
   | P1: X=1           |               | C1: Y=1           |
   | P2: read Y → a    |               | C2: read X → b    |
   +-------------------+               +-------------------+
15. P1<P2; C1<C2; '<' = occurs before; each read sees last prior write in one common order (SC model).
16. P1 P2 C1 C2 → a=____; b=____; P1 C1 P2 C2 → a=____; b=____; P1 C1 C2 P2 → a=____; b=____.
17. C1 C2 P1 P2 → a=____; b=____; C1 P1 C2 P2 → a=____; b=____; C1 P1 P2 C2 → a=____; b=____.
18. 4 positions choose 2 for P1,P2 → (4×3)/(2×1)=____; distinct rows 16–17=____; missing orders=____.
19. a=0 → P2<C1; b=0 → C2<P1; concatenate P1<P2<____<____<P1 → possible? ____.
20. Store buffering = each CPU's write not yet observable to peer; model: P1 pending X=1; C1 pending Y=1.
   shared X=0,Y=0       CPU0 pending [X=1]       CPU1 pending [Y=1]
21. P2 before peer publication → a=____; C2 before peer publication → b=____; publish both → (X,Y)=(____,____).
22. Wake test (immediate-wake model): CPU0 wakes if a=1; CPU1 wakes if b=1; (a,b)=(0,0) → wakes=____.
23. Full barriers order each write before subsequent read; P1 → barrier → P2; C1 → barrier → C2.
24. Use 19–23: (a,b)=(0,0) allowed under SC? ____; under store-buffer model? ____; paired barriers? ____.
25. Fill outcomes: (0,0)→____; (0,1)→____; (1,0)→____; (1,1)→____; count outcomes guaranteeing ≥1 wake=____.
26. 16–25 → TODO 2,3,4; model enumeration ≠ hardware reproduction; paired-barrier proof ≠ throughput measurement.
---
27. Real ptr_ring: producer slot holds nonzero pointer → -ENOSPC; zero → 0; empty ring size=0 → -EINVAL.
28. Source: include/linux/ptr_ring.h:108–117,287–316,506–517; batch = 2×SMP_CACHE_BYTES/sizeof(pointer).
29. Model configuration: SMP_CACHE_BYTES=64, sizeof(pointer)=8 → 2×64/8=____; size=4 → floor(4/2)=____.
30. Raw batch>floor(size/2) → batch=1; 29 → batch=____; size=64 → floor(64/2)=____; batch=____.
31. 64 slots, head=0, tail=0, producer=0, all occupied; first removal → head=1, 1-0=____; ≥batch? ____.
    queue[0]   → packet 11       head=0 → 1
    queue[1]   → packet 22       tail=0 → ____
    ...                         producer=0
    queue[63]  → packet 704
32. 15 removals → head=15; head-tail=15-0=____; slot[0] cleared? ____; producer can reuse slot[0]? ____.
33. 16 removals → head=16; head-tail=16-0=____; cleared indices={0...____}; tail=____; reusable slots=____.
34. Contrast: unread=64-15=____; reusable=____; unread=64-16=____; reusable=____; 64-unread≠reusable? ____.
35. Capacity 1 → floor(1/2)=____; raw batch=16 → batch=____; consume 1 → head wraps to____; tail wraps to____.
36. Capacity 5 → floor(5/2)=____; raw batch=16 → batch=____; from head=4, tail=4, consume 1 → next head=____.
37. Source: drivers/net/tun.c:2222–2227; stopped=1 → cons_cnt += consumed; wake if cons_cnt≥floor(size/2) OR empty.
38. size=4, cons_cnt=0, unread=4 → consume 1: cons_cnt=____, unread=____, wake? ____; consume 1: cnt before reset=____, wake? ____.
39. size=5, cons_cnt=0, unread=1 → consume 1: cnt=____, unread=____, threshold=____; wake? ____; cnt after=____.
40. size=64, cons_cnt=0, unread=64 → consume 16: cnt=____, reusable=____, threshold=____; wake required? ____.
41. 29–40 → TODO 1,5; consumed count ≠ cleared count; threshold policy ≠ stale observation; verify each separately.
---
42. Source baseline: Linux commit d00c7369ef24ac8e0383de0fd8ef3384de20bcfa; driver exercises model, not Linux v6.14 code.
43. drivers/net/tun.c:1124–1136 → flag=1 ∧ interface up=1 ∧ qdisc present=1 ∧ full=1 → stop branch=____.
44. (flag,up,qdisc,full)=(0,1,1,1) → stop=____; (1,0,1,1) → ____; (1,1,0,1) → ____; (1,1,1,0) → ____.
45. Source: 1130 stop → 1132 barrier → 1133 check (0=space, -ENOSPC=full) → 1134 wake; check=0 → branch=____.
46. Same source: check=-ENOSPC → branch=____; producer_lock held throughout; consumer_lock distinct → CPU1 may run? ____.
47. Source: 2236 consumer_lock → 2237 consume → 2238 ptr!=NULL → 2239 wake helper → 2241 unlock → 2242 return.
48. ptr=0 → helper calls=____; ptr=11 (packet ID) → helper calls=____; consumed argument=____.
49. Source: 2207 flag,2211 running,2215 queue owner → (flag,up,owner)=(1,1,0) → return? ____; (1,0,1)→____.
50. Source: 2221 barrier → 2222 stopped? → 2223 cnt += consumed → 2224 threshold OR 2225 empty → 2226 wake → 2227 reset.
51. Queue down due to shutdown: up=0, stopped=1, space=1 → wake permitted? ____; compare 43–44 → invariant=____.
52. 5 packets, ring=4, pending=1 → read 2 packets → unread=____, pending=____; after permitted insertion of 55 → unread=____.
53. Write TODO 1–5 in tun_race_lab.c; execute 7 test inputs; fill (free,stopped,unread,cnt,wake calls) per event.
    Trials use threshold policy, not immediate-wake model; CHECK_FULL saves result; STOP_TX uses saved result.
54. Trace IDs = models; no real kernel addresses, no device configuration, no packet injection, no live CPU scheduling claims.
55. Actual source: https://github.com/torvalds/linux/blob/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa/drivers/net/tun.c
56. Ring source: https://github.com/torvalds/linux/blob/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa/include/linux/ptr_ring.h
57. Patch: https://github.com/torvalds/linux/commit/d00c7369ef24ac8e0383de0fd8ef3384de20bcfa
58. Memory model: tools/memory-model/Documentation/recipes.txt (same commit), Store buffering (SB).
---
59. F1: no recheck → 5–8 → free=____,stopped=____,pending=____ → progress=0 despite capacity>0 ✗.
60. F2: recheck without paired ordering → 20–24 → (a,b)=(____,____) → wake calls=0 ✗.
61. F3: producer_lock=consumer_lock assumption → 2 distinct locks → assumed exclusion=1,actual cross-side exclusion=0 ✗.
62. F4: consume=clear assumption → size=64,batch=16,consume=15 → expected reusable=15,actual reusable=____ ✗.
63. F5: wake every consume → size=4,stop=1,cons_cnt=0,remove=1,unread=3 → actual policy wake=____; claimed=1 ✗.
64. F6: threshold only → size=5,unread=1,remove=1,cnt=1 → empty=____; threshold reached=____; omitted OR branch ✗.
65. F7: wake after shutdown → up=0,stopped=1,space=1 → permitted=0,unconditional wake=1 ✗.
66. F8: queue owner mismatch → owner=0 → permitted=0,unconditional wake=1 ✗.
67. F9: flag=0 OR qdisc=0 → full ring → opt-in stop path disabled; assume stop=1 ✗.
68. F10: size=0 → check=-EINVAL; size=4,slot occupied → -ENOSPC; treating both as same state ✗.
69. F11: consume NULL → ptr=0 → helper calls=0; increment cons_cnt by 1 ✗.
70. F12: producer-side wake resets cons_cnt without consumer lock → wrong ownership; count invariant unproved ✗.
71. F13: source model 4 slots ≠ actual TUN capacity; symbolic 0x100 ≠ observed pointer; model run ≠ actual hardware test ✗.
72. F14: CPU0 stop and CPU1 wake ≠ epoll readiness; network TX scheduling ≠ userspace read notification ✗.
73. F15: IFF_BACKPRESSURE patch ≠ proof of installed WARP bug; v6.14 baseline ≠ commit d00c7369ef24 ✗.
74. F16: kernel compile success ≠ module execution ≠ real network test; report each independently ✗.
75. F17: new inputs without definition: ____; source lines without source: ____; fabricated runtime measurements: ____.
76. NEW THINGS INTRODUCED WITHOUT DERIVATION: ____ ; nonempty → REJECT ✗.