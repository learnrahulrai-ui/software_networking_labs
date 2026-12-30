# veth write order: fill by hand, then run the code

Measured on Intel Xeon 2.60 GHz, 4 processors, g++ -O2 -g, December 30, 2026.

```
run                      rounds    signal_first   stuck
mov, mov                1000000               0       0
movnti, mov             1000000            4792    4053
movnti, sfence, mov     1000000               0       0
```

```
mark   = "receiver was told"   1 = told    0 = not told
signal = "receiver, run now"   1 = run     0 = nothing to do
A = sender on processor 0      B = receiver on processor 2

        A                                   B
  mark = 1   ----- late ------------+
  signal = 1 ---> lands ---> B reads signal = 1
                             B reads mark   = 0   signal_first + 1
                             B writes mark  = 0
                             B idle          |
                             mark = 1 <------+   stuck + 1
```

Middle first: the late write.

01. mark in memory = 0, A's late write = 1 lands last → mark = ____
02. mark in memory = 0, A's write = 1 lands, then B's write = 0 lands → mark = ____
03. line 01 mark = ____ , receiver idle = 1 → stuck? ✓ / ✗
04. line 02 mark = ____ , receiver idle = 1 → stuck? ✓ / ✗

The measured numbers.

05. signal_first - stuck = 4792 - 4053 = ____
06. line 05 rounds: B read mark = 0, then A's 1 landed, then B's 0 landed → mark = ____
07. line 06 = line 01 or line 02? ____
08. 1000000 / 4053 = ____ remainder ____ → 1 stuck round in ____
09. stuck in 9 runs of 1000000: 64, 5, 46, 1174, 24, 4053, 489, 9027, 723 → sum = ____ of 9000000 → largest / smallest = 9027 / 5 = ____ remainder ____
10. mov, mov: 0 of 1000000. 0 seen → proof for x86? The rule comes from the processor manual, the 0 only agrees with it. Write "rule" or "count": ____

The ring after 1 stuck round. Slots = 256, receiver takes 0.

11. packets in ring = 0, packet 2 arrives, sender reads mark = 1 → wake-up sent = ____ , ring = ____
12. packet 3 arrives → ring = ____
13. packet 130 arrives → ring = 130 - 1 = ____
14. packet 257 arrives → ring = ____ , free slots = 256 - ____ = ____
15. packet 258 arrives → free slots = ____ → fits? ✓ / ✗
16. 1500 bytes per packet, ring full → 256 x 1500 = ____ bytes waiting
17. 100000 packets per second → ring full after 256 / 100000 = ____ seconds

Where the barrier goes. Two places, one works.

```
place P:  [barrier]  mark = 1             signal = 1
place Q:             mark = 1  [barrier]  signal = 1
```

18. place P: writes before the barrier = ____ , writes after = ____
19. place Q: writes before the barrier = ____ , writes after = ____
20. napi_schedule_prep() is a full barrier at place ____ → veth before the fix had a barrier at P? ✓ / ✗
21. line 18: is mark ordered before signal? ✓ / ✗
22. line 19: is mark ordered before signal? ✓ / ✗

Now the code, one block at a time.

23. fill TODO 2 → build → run → run 2 stuck = ____
24. fill TODO 1 → build → run → run 3 stuck = ____
25. fill TODO 3 → in_ring 0 → ____ , 255 → ____ , 256 → ____ , sum = ____
26. swap TODO 1 for _mm_lfence → run 3 stuck = ____
27. swap TODO 1 for _mm_pause → run 3 stuck = ____

Failures to expect.

```
F1  line 05: 4792 stuck instead of 4053   739 rounds had a late read and a normal end
F2  TODO 2: mark == 0 marked as stuck     mark = 0 sends the next wake-up
F3  line 15: packet 257 called the first without a slot    packet 1 left the ring in line 11
F4  run 2 stuck = 0 on some runs          run again, 9 runs gave 5 to 9027
F5  "x86 has the veth bug"                veth compiles to mov, mov on x86 → 0
```

Limits: movnti is an x86 instruction whose write may land late. It stands in for an ordinary ARM64 write. This measures the shape of the bug, not the veth driver.
