---------------------------- MODULE LateQuestion ----------------------------
(* Geany with 2 open files. Another program may write each file.
   Every check of the file on disk ends in a question on the screen, the bar.
   Mode "before":  the check shows the bar itself (Geany 2.0).
   Mode "today":   the check only puts the bar in a waiting line (2.1 and newest).
   Mode "fixed":   as today, but Save empties the waiting line first. *)
EXTENDS Naturals
CONSTANTS Docs, Writes, Mode

VARIABLES
  disk,     \* version of the file on disk
  seen,     \* version that Geany has noticed (the file time it keeps)
  known,    \* version that the user has loaded, or was asked about
  changed,  \* unsaved text in the window
  bar,      \* the question is on the screen, the text is locked
  waiting,  \* files whose question waits for a quiet moment
  cur,      \* the file in front
  lost      \* a version was overwritten and the user was never asked

vars == <<disk, seen, known, changed, bar, waiting, cur, lost>>

Init == /\ disk = [d \in Docs |-> 0]
        /\ seen = disk
        /\ known = disk
        /\ changed = [d \in Docs |-> FALSE]
        /\ bar = changed
        /\ waiting = {}
        /\ cur \in Docs
        /\ lost = FALSE

News(d) == seen[d] < disk[d]

\* What a check does, for the file d that is in front afterwards.
Check(d) == /\ seen' = [seen EXCEPT ![d] = disk[d]]
            /\ bar' = [bar EXCEPT ![d] = @ \/ (News(d) /\ Mode = "before")]
            /\ waiting' = IF News(d) /\ Mode # "before" THEN waiting \cup {d} ELSE waiting

Type == /\ ~bar[cur]
        /\ changed' = [changed EXCEPT ![cur] = TRUE]
        /\ UNCHANGED <<disk, seen, known, bar, waiting, cur, lost>>

Other(d) == /\ disk[d] < Writes
            /\ disk' = [disk EXCEPT ![d] = @ + 1]
            /\ UNCHANGED <<seen, known, changed, bar, waiting, cur, lost>>

\* A click on another tab, or on the window.
Front(d) == /\ cur' = d
            /\ Check(d)
            /\ UNCHANGED <<disk, known, changed, lost>>

\* The quiet moment: the question is shown only for the file in front.
\* Today the question of any other file is thrown away. The fix keeps it.
Quiet(d) == /\ d \in waiting
            /\ waiting' = IF Mode = "fixed" /\ d # cur THEN waiting ELSE waiting \ {d}
            /\ bar' = [bar EXCEPT ![d] = @ \/ d = cur]
            /\ UNCHANGED <<disk, seen, known, changed, cur, lost>>

\* Save (d = cur) or Save All (any d with unsaved text).
Asks(d) == \/ bar[d]
           \/ Mode = "before" /\ News(d)
           \/ Mode = "fixed" /\ (News(d) \/ d \in waiting)

Save(d) == /\ changed[d]
           /\ IF Asks(d)
              THEN /\ bar' = [bar EXCEPT ![d] = TRUE]     \* asks first, writes nothing
                   /\ seen' = [seen EXCEPT ![d] = disk[d]]
                   /\ waiting' = waiting \ {d}
                   /\ cur' = d
                   /\ UNCHANGED <<disk, known, changed, lost>>
              ELSE /\ lost' = (lost \/ known[d] < disk[d])
                   /\ waiting' = IF News(d) THEN waiting \cup {d} ELSE waiting
                   /\ seen' = [seen EXCEPT ![d] = disk[d]]
                   /\ known' = [known EXCEPT ![d] = disk[d]]
                   /\ changed' = [changed EXCEPT ![d] = FALSE]
                   /\ UNCHANGED <<disk, bar, cur>>

\* Reload, Overwrite or Cancel: the user decides, and knows it.
Answer(d) == /\ bar[d]
             /\ bar' = [bar EXCEPT ![d] = FALSE]
             /\ known' = [known EXCEPT ![d] = seen[d]]
             /\ \E c \in {TRUE, FALSE}: changed' = [changed EXCEPT ![d] = c]
             /\ UNCHANGED <<disk, seen, waiting, cur, lost>>

Next == Type \/ \E d \in Docs: Other(d) \/ Front(d) \/ Quiet(d) \/ Save(d) \/ Answer(d)

Spec == Init /\ [][Next]_vars

\* No text of another program is overwritten without a question first.
AskedFirst == ~lost
=============================================================================
