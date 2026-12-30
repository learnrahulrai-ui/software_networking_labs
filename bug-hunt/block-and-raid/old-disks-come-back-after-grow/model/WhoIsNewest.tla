---- MODULE WhoIsNewest ----
\* A mirror is moved from an old disk to a new one. The old disk stays plugged in.
\* At a restart the disks show up one by one, in any order.
EXTENDS Naturals
CONSTANTS Rule, MayGrow
\* Rule = "first"    : the first disk that shows up wins, always (must fail, checks the model)
\*        "mismatch" : a disk whose size differs from the first one is refused. Same size: the newer count wins (today)
\*        "count"    : the newer count wins, whatever the size (trial fix)
VARIABLES saved, count, size, member, up, latest, reads
vars == <<saved, count, size, member, up, latest, reads>>
Disks == {"old", "new"}
Init == /\ saved = [d \in Disks |-> 0] /\ count = [d \in Disks |-> 1] /\ size = [d \in Disks |-> 1]
        /\ member = "old" /\ up = TRUE /\ latest = 0 /\ reads = 0
Write == /\ up /\ latest < 3 /\ latest' = latest + 1 /\ saved' = [saved EXCEPT ![member] = latest + 1]
         /\ reads' = latest + 1 /\ UNCHANGED <<count, size, member, up>>
Swap  == /\ up /\ member = "old" /\ member' = "new"
         /\ saved' = [saved EXCEPT !["new"] = saved["old"]] /\ count' = [count EXCEPT !["new"] = count["old"] + 1]
         /\ size' = [size EXCEPT !["new"] = size["old"]] /\ UNCHANGED <<up, latest, reads>>
Grow  == /\ MayGrow /\ up /\ member = "new" /\ size["new"] = 1 /\ size' = [size EXCEPT !["new"] = 2]
         /\ count' = [count EXCEPT !["new"] = @ + 1] /\ UNCHANGED <<saved, member, up, latest, reads>>
Stop  == up /\ up' = FALSE /\ UNCHANGED <<saved, count, size, member, latest, reads>>
Newer(a, b) == IF count[a] >= count[b] THEN a ELSE b
Pick(f, s) == CASE Rule = "first" -> f
                [] Rule = "mismatch" -> IF size[f] # size[s] THEN f ELSE Newer(f, s)
                [] OTHER -> Newer(f, s)
Start(f, s) == /\ ~up /\ up' = TRUE /\ member' = IF member = "new" THEN Pick(f, s) ELSE "old"
               /\ reads' = saved[member'] /\ UNCHANGED <<saved, count, size, latest>>
Next == Write \/ Swap \/ Grow \/ Stop \/ Start("old", "new") \/ Start("new", "old")
Spec == Init /\ [][Next]_vars
NothingGoesBack == up => reads = latest
====
