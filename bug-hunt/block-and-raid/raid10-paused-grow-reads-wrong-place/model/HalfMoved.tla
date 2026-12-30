---- MODULE HalfMoved ----
\* An array is grown. Block i moves from place i+1 to place i, lowest first.
\* "moved" blocks have been moved so far. Work can be paused at any point.
EXTENDS Naturals
CONSTANTS Last, Judge, Restart
\* Judge = "worker"   : look at whether the mover runs right now (RAID 10)
\*         "progress" : look at how far the mover got (RAID 5)
\*         "none"     : always use the old place (must fail, checks the model)
VARIABLES place, moved, running, latest
vars == <<place, moved, running, latest>>
Blocks == 0..Last
Init == /\ place = [p \in 0..(Last+1) |-> IF p = 0 THEN <<99, 0>> ELSE <<p-1, 0>>]
        /\ moved = 0 /\ running = TRUE /\ latest = [i \in Blocks |-> 0]
UseNew(i) == /\ i < moved
             /\ CASE Judge = "worker" -> running [] Judge = "progress" -> TRUE [] OTHER -> FALSE
Where(i) == IF UseNew(i) THEN i ELSE i + 1
Move   == /\ running /\ moved <= Last
          /\ place' = [place EXCEPT ![moved] = place[moved + 1]]
          /\ moved' = moved + 1 /\ UNCHANGED <<running, latest>>
Pause  == running /\ running' = FALSE /\ UNCHANGED <<place, moved, latest>>
Resume == ~running /\ running' = TRUE /\ UNCHANGED <<place, moved, latest>>
\* After a restart the array waits for its first write before the mover starts.
Reboot == Restart /\ running' = FALSE /\ UNCHANGED <<place, moved, latest>>
Write(i) == /\ latest[i] = 0 /\ latest' = [latest EXCEPT ![i] = 1]
            /\ place' = [place EXCEPT ![Where(i)] = <<i, 1>>]
            /\ UNCHANGED <<moved, running>>
Next == Move \/ Pause \/ Resume \/ Reboot \/ \E i \in Blocks : Write(i)
Spec == Init /\ [][Next]_vars
ReadsAreRight == \A i \in Blocks : place[Where(i)] = <<i, latest[i]>>
====
