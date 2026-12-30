---- MODULE TwoTables ----
\* A volume moves block i from place i+1 to place i, lowest first.
\* A command loads a second table: it reads "moved so far" from the disk.
\* Later the first table is stopped and the second one takes over.
EXTENDS Naturals
CONSTANTS Last, LookAgain, StopFirst
\* LookAgain : read "moved so far" again when taking over (trial fix)
\* StopFirst : stop the mover before the second table reads (also safe)
VARIABLES place, onDisk, live, new, latest
vars == <<place, onDisk, live, new, latest>>
Blocks == 0..Last
None == Last + 9
Init == /\ place = [p \in 0..(Last+1) |-> IF p = 0 THEN <<99, 0>> ELSE <<p-1, 0>>]
        /\ onDisk = 0 /\ live = 0 /\ new = None /\ latest = [i \in Blocks |-> 0]
Where(i) == IF i < live THEN i ELSE i + 1
Move == /\ live <= Last /\ ~(StopFirst /\ new # None)
        /\ place' = [place EXCEPT ![live] = place[live + 1]]
        /\ live' = live + 1 /\ onDisk' = live + 1 /\ UNCHANGED <<new, latest>>
Load == new = None /\ new' = onDisk /\ UNCHANGED <<place, onDisk, live, latest>>
Take == /\ new # None /\ live' = (IF LookAgain THEN onDisk ELSE new) /\ new' = None
        /\ onDisk' = live' /\ UNCHANGED <<place, latest>>
Write(i) == /\ latest[i] < 2 /\ latest' = [latest EXCEPT ![i] = @ + 1]
            /\ place' = [place EXCEPT ![Where(i)] = <<i, latest[i] + 1>>]
            /\ UNCHANGED <<onDisk, live, new>>
Next == Move \/ Load \/ Take \/ \E i \in Blocks : Write(i)
Spec == Init /\ [][Next]_vars
ReadsAreRight == \A i \in Blocks : place[Where(i)] = <<i, latest[i]>>
====
