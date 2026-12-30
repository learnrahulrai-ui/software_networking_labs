--------------------------- MODULE UnpackRecover ---------------------------
(* "git unpack-objects -r" reads a damaged pack object by object.           *)
(* Source: git b8df996a24, builtin/unpack-objects.c, object-file.c.         *)
EXTENDS Naturals, FiniteSets
CONSTANTS N,           \* objects in the pack
          Transaction  \* TRUE: objects wait in a temporary folder until the commit at the end
VARIABLES cut,     \* the program dies when it reaches this object, N+1 = undamaged pack
          i, staged, saved, state
vars == <<cut, i, staged, saved, state>>
Init == cut \in 1..(N+1) /\ i = 1 /\ staged = {} /\ saved = {} /\ state = "reading"
Read == /\ state = "reading" /\ i <= N /\ i # cut
        /\ IF Transaction THEN staged' = staged \cup {i} /\ UNCHANGED saved
                          ELSE saved' = saved \cup {i} /\ UNCHANGED staged
        /\ i' = i + 1 /\ UNCHANGED <<cut, state>>
Die == /\ state = "reading" /\ i = cut /\ i <= N   \* die("early EOF"): the exit handler removes the folder
       /\ staged' = {} /\ state' = "died" /\ UNCHANGED <<cut, i, saved>>
Commit == /\ state = "reading" /\ i = N + 1
          /\ saved' = saved \cup staged /\ staged' = {} /\ state' = "done" /\ UNCHANGED <<cut, i>>
Next == Read \/ Die \/ Commit
Spec == Init /\ [][Next]_vars
\* The promise of -r: "recover as many objects as possible".
SavesWhatItRead == state \in {"died", "done"} => saved = 1..(i-1)
=============================================================================
