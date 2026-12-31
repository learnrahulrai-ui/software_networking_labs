----------------------------- MODULE ZeroPoint -----------------------------
(* One file, 4 blocks of 4 KB. Machines A and B take turns, each opens, writes, closes. Nothing overlaps. *)
(* A keeps two notes: how long the file is, and "above here the server has nothing" (zero point).         *)
EXTENDS Naturals
CONSTANT RaiseZeroPoint        \* TRUE = the trial fix: a longer file on the server moves the zero point, too
VARIABLES srv,                 \* the file on the server: block -> who wrote it ("-", "a", "b", "c", "0")
          zp, size,            \* A's two notes
          step
vars == <<srv, zp, size, step>>
Blocks == 0..3
\* 5000 bytes = blocks 0 and 1 (part). 9000 more = the rest of 1, all of 2, most of 3. The last write is 100 bytes in block 3.
Init == srv = [i \in Blocks |-> "-"] /\ zp = 0 /\ size = 0 /\ step = "A writes"
AWrites == step = "A writes" /\ srv' = [srv EXCEPT ![0] = "a", ![1] = "a"] /\ zp' = 2 /\ size' = 2 /\ step' = "B adds"
BAdds   == step = "B adds" /\ srv' = [srv EXCEPT ![2] = "b", ![3] = "b"] /\ step' = "A opens" /\ UNCHANGED <<zp, size>>
AOpens  == step = "A opens" /\ size' = 4 /\ zp' = (IF RaiseZeroPoint THEN 4 ELSE zp) /\ step' = "A changes" /\ UNCHANGED srv
AChanges == step = "A changes" /\ step' = "end" /\ UNCHANGED <<zp, size>>
            /\ srv' = [srv EXCEPT ![3] = IF 3 >= zp THEN "zeros + c" ELSE "b + c"]
Next == AWrites \/ BAdds \/ AOpens \/ AChanges \/ (step = "end" /\ UNCHANGED vars)
Spec == Init /\ [][Next]_vars
NobodysBytesVanish == step = "end" => srv[3] = "b + c"
=============================================================================
