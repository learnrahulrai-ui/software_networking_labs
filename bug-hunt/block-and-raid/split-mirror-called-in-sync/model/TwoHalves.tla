---- MODULE TwoHalves ----
\* A mirror with two halves. Either half can run alone when the other one is not there.
\* A half that comes back is copied to, or it is called up to date without a copy.
EXTENDS Naturals
CONSTANTS CountsAlone, BothMayRun, Rule
\* CountsAlone = FALSE : an array with a missing half does not raise its count (known bug, before Aug 2006)
\* BothMayRun  = FALSE : only half A ever runs alone
\* Rule = "count"   : up to date if its count is not lower than the running half's (today)
\*        "members" : also ask whether the coming half itself says that the running half was gone (trial fix)
VARIABLES data, count, sawGone, mode, n
vars == <<data, count, sawGone, mode, n>>
H == {"A", "B"}
Other(h) == IF h = "A" THEN "B" ELSE "A"
Init == /\ data = [h \in H |-> {}] /\ count = [h \in H |-> 1] /\ sawGone = [h \in H |-> FALSE]
        /\ mode = "both" /\ n = 0
WriteBoth  == mode = "both" /\ n < 4 /\ n' = n + 1 /\ data' = [h \in H |-> data[h] \cup {n}] /\ UNCHANGED <<count, sawGone, mode>>
Alone(h)   == /\ mode \in {"both", Other(h)} /\ (BothMayRun \/ h = "A") /\ mode' = h
              /\ sawGone' = [sawGone EXCEPT ![h] = TRUE]
              /\ count' = [count EXCEPT ![h] = IF CountsAlone THEN @ + 1 ELSE @] /\ count[h] < 4 /\ UNCHANGED <<data, n>>
WriteAlone(h) == mode = h /\ n < 4 /\ n' = n + 1 /\ data' = [data EXCEPT ![h] = @ \cup {n}] /\ UNCHANGED <<count, sawGone, mode>>
UpToDate(c, r) == count[c] >= count[r] /\ (Rule = "members" => ~sawGone[c])
ComesBack(c) == LET r == Other(c) IN
                /\ mode = r /\ mode' = "both"
                /\ data' = IF UpToDate(c, r) THEN data ELSE [data EXCEPT ![c] = data[r]]
                /\ count' = [h \in H |-> IF count["A"] > count["B"] THEN count["A"] ELSE count["B"]]
                /\ sawGone' = [h \in H |-> FALSE] /\ UNCHANGED n
Next == WriteBoth \/ \E h \in H : Alone(h) \/ WriteAlone(h) \/ ComesBack(h)
Spec == Init /\ [][Next]_vars
InSyncMeansEqual == mode = "both" => data["A"] = data["B"]
====
