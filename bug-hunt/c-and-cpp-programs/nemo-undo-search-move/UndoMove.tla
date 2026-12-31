------------------------------ MODULE UndoMove ------------------------------
(* Files are taken from several folders and moved into 1 folder. Then Undo.
   The move notes a pair (from, to) for every file, and the folder of the
   first file. Mode "today": Undo uses only that 1 folder.
   Mode "fixed": Undo uses the pairs. *)
EXTENDS Naturals, FiniteSets
CONSTANTS Files, Folders, Target, Mode

VARIABLES
  place,    \* folder of each file
  start,    \* place of each file before the last move
  note,     \* pairs: for each moved file the folder it came from
  first,    \* the 1 folder that is noted too
  phase     \* "ready", "moved", "undone"

vars == <<place, start, note, first, phase>>
None == "none"

Init == /\ place \in [Files -> Folders \ {Target}]
        /\ start = place
        /\ note = [f \in Files |-> None]
        /\ first = None
        /\ phase = "ready"

\* The user selects the files S, in a folder or in a list of search results.
Move(S, f1) == /\ phase = "ready"
               /\ f1 \in S
               /\ start' = place
               /\ note' = [f \in Files |-> IF f \in S THEN place[f] ELSE None]
               /\ first' = place[f1]
               /\ place' = [f \in Files |-> IF f \in S THEN Target ELSE place[f]]
               /\ phase' = "moved"

Undo == /\ phase = "moved"
        /\ place' = [f \in Files |-> IF note[f] = None THEN place[f]
                                     ELSE IF Mode = "today" THEN first ELSE note[f]]
        /\ phase' = "undone"
        /\ UNCHANGED <<start, note, first>>

Again == /\ phase = "undone"
         /\ phase' = "ready"
         /\ UNCHANGED <<place, start, note, first>>

Next == (\E S \in SUBSET Files: \E f1 \in S: Move(S, f1)) \/ Undo \/ Again
Spec == Init /\ [][Next]_vars

\* Undo brings every file back to where it was.
BackHome == phase = "undone" => place = start
\* The same, when all files came from 1 folder: true today as well.
OneFolder == (phase = "undone" /\ Cardinality({note[f] : f \in Files} \ {None}) = 1) => place = start
=============================================================================
