------------------------------ MODULE SwitchInto ------------------------------
(* git switch --recurse-submodules: a trial run in the submodule, then the write *)
(* with "force", because "everything was checked".                               *)
EXTENDS Naturals
CONSTANTS TrialLooksAtNewFiles,     \* does the trial run see files that Git does not track? (no today)
          TrialLooksAtChangedFiles  \* does it see changes in tracked files? (yes today)
VARIABLES pc, kind, file
vars == <<pc, kind, file>>
Init == pc = "trial" /\ kind \in {"no file", "new file", "changed file"} /\ file = IF kind = "no file" THEN "none" ELSE "mine"
Trial == /\ pc = "trial" /\ UNCHANGED <<kind, file>>
         /\ pc' = IF (kind = "new file" /\ TrialLooksAtNewFiles) \/ (kind = "changed file" /\ TrialLooksAtChangedFiles) THEN "refused" ELSE "write"
Write == pc = "write" /\ pc' = "done" /\ file' = "theirs" /\ UNCHANGED kind   \* read-tree -u --reset: asks nobody
Next == Trial \/ Write
Spec == Init /\ [][Next]_vars
MyFileStays == kind # "no file" => file = "mine"
=============================================================================
