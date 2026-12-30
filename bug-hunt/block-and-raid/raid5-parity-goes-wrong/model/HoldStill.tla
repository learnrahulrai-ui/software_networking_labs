---- MODULE HoldStill ----
\* One row of a RAID 5: a busy block, a quiet block, one parity block.
\* parity = busy + quiet. A write updates parity from the old block on disk.
\* With "skip" the array does not copy the page. It reads it twice:
\* once for the parity, once when the disk takes the data.
EXTENDS Naturals
CONSTANTS Reader, RefuseIfMounted
\* Reader = "never"  : nobody tells the file to hold still (why the flag exists)
\*          "live"   : the file asks the disk each time (before Sep 2020)
\*          "mount"  : the file asks once, at mount (since Sep 2020)
VARIABLES mounted, fileFlag, skip, page, dirty, busy, forParity, disk, parity
vars == <<mounted, fileFlag, skip, page, dirty, busy, forParity, disk, parity>>
Quiet == 1
Init == /\ mounted = FALSE /\ fileFlag = FALSE /\ skip = FALSE /\ page = 0
        /\ dirty = FALSE /\ busy = FALSE /\ forParity = 0 /\ disk = 0 /\ parity = Quiet
MustHold == CASE Reader = "never" -> FALSE [] Reader = "live" -> skip [] OTHER -> fileFlag
Mount  == /\ ~mounted /\ mounted' = TRUE /\ fileFlag' = skip
          /\ UNCHANGED <<skip, page, dirty, busy, forParity, disk, parity>>
SkipOn == /\ ~skip /\ ~busy /\ ~(RefuseIfMounted /\ mounted) /\ skip' = TRUE
          /\ UNCHANGED <<mounted, fileFlag, page, dirty, busy, forParity, disk, parity>>
Change == /\ mounted /\ page < 3 /\ ~(busy /\ MustHold)
          /\ page' = page + 1 /\ dirty' = TRUE
          /\ UNCHANGED <<mounted, fileFlag, skip, busy, forParity, disk, parity>>
Begin  == /\ dirty /\ ~busy /\ busy' = TRUE /\ dirty' = FALSE /\ forParity' = page
          /\ UNCHANGED <<mounted, fileFlag, skip, page, disk, parity>>
Finish == /\ busy /\ busy' = FALSE
          /\ disk' = IF skip THEN page ELSE forParity
          /\ parity' = (parity + forParity) - disk
          /\ UNCHANGED <<mounted, fileFlag, skip, page, dirty, forParity>>
Next == Mount \/ SkipOn \/ Change \/ Begin \/ Finish
Spec == Init /\ [][Next]_vars
\* If the quiet block's disk is lost, it is rebuilt as parity - busy.
QuietCanBeRebuilt == ~busy => parity = disk + Quiet
====
