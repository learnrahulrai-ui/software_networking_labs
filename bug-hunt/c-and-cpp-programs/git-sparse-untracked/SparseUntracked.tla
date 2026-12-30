--------------------------- MODULE SparseUntracked ---------------------------
(* unpack_trees() for 1 path that the other branch adds.                       *)
(* Before = 1 file of the user may lie at that path, not tracked by Git.       *)
EXTENDS Naturals
CONSTANTS Sparse,    \* is sparse checkout on?
          OnReject   \* what loop 2 does with a refused path: "error" (before 2.27), "warning" (since 2.27), "nocheck"
VARIABLES pc, mine, inCone, newSkip, added, refused, file, said
vars == <<pc, mine, inCone, newSkip, added, refused, file, said>>
Init == /\ pc = "merged_entry" /\ mine \in BOOLEAN /\ inCone \in (IF Sparse THEN BOOLEAN ELSE {TRUE})
        /\ newSkip = FALSE /\ added = FALSE /\ refused = FALSE /\ said = "nothing"
        /\ file = IF mine THEN "mine" ELSE "none"
Same(v) == UNCHANGED v
(* merged_entry(): with sparse checkout the check is put off, by setting newSkip *)
MergedEntry == /\ pc = "merged_entry" /\ added' = TRUE /\ newSkip' = Sparse
               /\ IF ~Sparse /\ mine THEN pc' = "stop" /\ said' = "would be overwritten"
                  ELSE pc' = (IF Sparse THEN "loop2" ELSE "update") /\ said' = said
               /\ Same(<<mine, inCone, refused, file>>)
(* loop 2: newSkip gets its right value, "do the real check now" *)
Loop2 == /\ pc = "loop2" /\ newSkip' = ~inCone
         /\ refused' = (OnReject # "nocheck" /\ added /\ inCone /\ mine)
         /\ IF refused' /\ OnReject = "error" THEN pc' = "stop" /\ said' = "would be overwritten"
            ELSE pc' = "update" /\ said' = IF refused' THEN "not updated" ELSE said
         /\ Same(<<mine, inCone, added, file>>)
(* check_updates(): writes every path that is wanted in the working tree *)
Update == /\ pc = "update" /\ pc' = "stop" /\ file' = IF newSkip THEN file ELSE "theirs"
          /\ Same(<<mine, inCone, newSkip, added, refused, said>>)
Next == MergedEntry \/ Loop2 \/ Update
Spec == Init /\ [][Next]_vars
MyFileStays == (pc = "stop" /\ mine) => file = "mine"
SaysTheTruth == (pc = "stop" /\ said = "not updated") => file = "mine"
=============================================================================
