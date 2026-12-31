---------------------------- MODULE AllEvents ----------------------------
(* One repeating event, once a week. The user opens one of its days, changes  *)
(* something, and presses Save for the whole series (or for all that follow). *)
(* A time is <<day, hour>>. An all day event ends at hour 0 of the next day.  *)
EXTENDS Integers, FiniteSets
CONSTANTS Length,    \* how the saved end is made: "before Sep 2025", "today", "fixed"
          Deleted    \* what happens to deleted days when the hour changes: "today", "fixed"

Weeks == 0..3
VARIABLES series,    \* what the calendar holds: allDay, start, end, title
          gone,      \* deleted days, kept as exact points <<day, hour>>
          dialog,    \* the copy of one day that the user edits
          asked,     \* the days that the user deleted, as the user thinks of them
          step
vars == <<series, gone, dialog, asked, step>>

Hours(e) == (e.end[1] - e.start[1]) * 24 + e.end[2] - e.start[2]
Shown == { w \in Weeks : <<7 * w, series.start[2]>> \notin gone }

Init == /\ series \in { [allDay |-> TRUE,  start |-> <<0, 0>>,  end |-> <<1, 0>>,  title |-> "a"],
                        [allDay |-> TRUE,  start |-> <<0, 0>>,  end |-> <<3, 0>>,  title |-> "a"],
                        [allDay |-> FALSE, start |-> <<0, 10>>, end |-> <<0, 11>>, title |-> "a"] }
        /\ gone = {} /\ asked = {} /\ dialog = series /\ step = "idle"

DeleteOne == /\ step = "idle" /\ asked = {}
             /\ \E w \in 1..3 : /\ gone' = {<<7 * w, series.start[2]>>}
                                /\ asked' = {w}
             /\ UNCHANGED <<series, dialog, step>>

Open == /\ step = "idle"
        /\ \E w \in Shown : dialog' = [series EXCEPT !.start[1] = @ + 7 * w, !.end[1] = @ + 7 * w]
        /\ step' = "edit" /\ UNCHANGED <<series, gone, asked>>

Rename  == dialog' = [dialog EXCEPT !.title = "b"]
Later   == ~dialog.allDay /\ dialog' = [dialog EXCEPT !.start[2] = 14, !.end[2] = 15]
ToHours == dialog.allDay /\ dialog' = [dialog EXCEPT !.allDay = FALSE, !.start[2] = 10, !.end = <<dialog.end[1] - 1, 11>>]
Edit == step = "edit" /\ (Rename \/ Later \/ ToHours) /\ step' = "save" /\ UNCHANGED <<series, gone, asked>>

NewEnd == LET s == <<series.start[1], dialog.start[2]>> IN
  CASE Length = "before Sep 2025" ->
         <<series.end[1] + (IF series.allDay = dialog.allDay THEN 0 ELSE IF dialog.allDay THEN -1 ELSE 1), dialog.end[2]>>
    [] Length = "today" ->
         IF dialog.allDay THEN <<s[1] + 1, 0>> ELSE <<s[1] + dialog.end[1] - dialog.start[1], dialog.end[2]>>
    [] Length = "fixed" ->
         <<s[1] + dialog.end[1] - dialog.start[1], dialog.end[2]>>

Save == /\ step = "save" /\ step' = "saved"
        /\ series' = [allDay |-> dialog.allDay, title |-> dialog.title,
                      start |-> <<series.start[1], dialog.start[2]>>, end |-> NewEnd]
        /\ gone' = IF Deleted = "fixed" THEN { <<p[1], dialog.start[2]>> : p \in gone } ELSE gone
        /\ UNCHANGED <<dialog, asked>>

Next == DeleteOne \/ Open \/ Edit \/ Save
Spec == Init /\ [][Next]_vars

\* What was saved is as long as what the user saw in the dialog.
SameLength  == step = "saved" => Hours(series) = Hours(dialog)
\* A day that the user deleted stays deleted.
StaysGone   == Shown \cap asked = {}
==========================================================================
