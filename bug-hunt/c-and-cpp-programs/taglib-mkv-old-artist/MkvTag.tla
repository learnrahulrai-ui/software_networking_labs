------------------------------ MODULE MkvTag ------------------------------
(* One field (the artist) of a Matroska file. A file holds a list of tags. Each tag has a level:
   "none" (written by ffmpeg) or "track" (written by TagLib), and a value. *)
EXTENDS Naturals, Sequences
CONSTANTS Rule           \* which tags a save removes: "track" (TagLib today), "seen" (trial fix), "nothing" (test of the model)
VARIABLES file, typed    \* the list of tags, and the last value that the user typed and saved
vars == <<file, typed>>
Values == {"new1", "new2"}

Seen(t) == t.level \in {"track", "none"}                      \* what the reader accepts
Shown(f) == LET s == SelectSeq(f, Seen) IN IF s = <<>> THEN "" ELSE s[1].value     \* the first one
Kept(t) == CASE Rule = "track"   -> t.level # "track"
             [] Rule = "seen"    -> ~Seen(t)
             [] Rule = "nothing" -> TRUE

Init == /\ file \in {<<>>, <<[level |-> "none", value |-> "old"]>>, <<[level |-> "track", value |-> "old"]>>}
        /\ typed = Shown(file)
Save(v) == /\ Len(file) < 4
           /\ file' = Append(SelectSeq(file, Kept), [level |-> "track", value |-> v])
           /\ typed' = v
Next == \E v \in Values : Save(v)
Spec == Init /\ [][Next]_vars
WhatYouTypedIsShown == Shown(file) = typed
=============================================================================
