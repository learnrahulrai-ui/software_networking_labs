------------------------------ MODULE Restore ------------------------------
(* One file on the host, a guest that keeps its text in memory.            *)
(* The guest asks the host for the date and decides: is my text still good?*)
EXTENDS Naturals
CONSTANTS MAX,      \* how many saves
          ANYDATE   \* TRUE: any other date counts. FALSE: only a later one
VARIABLES host, guest, now, read
vars == <<host, guest, now, read>>

Init == host = [text |-> 1, date |-> 1] /\ guest = [text |-> 1, date |-> 1] /\ now = 1 /\ read = "nothing"

\* every save makes a new text with the date of now
Save    == now < MAX /\ now' = now + 1 /\ host' = [text |-> now + 1, date |-> now + 1] /\ read' = "nothing" /\ UNCHANGED guest
\* cp -p, mv, rsync -a, tar x: an older text comes back with its own date
Restore == \E v \in 1..(host.date - 1) : host' = [text |-> v, date |-> v] /\ read' = "nothing" /\ UNCHANGED <<guest, now>>
\* the guest opens and reads the file
Look    == LET new == IF ANYDATE THEN host.date # guest.date ELSE host.date > guest.date
               t   == IF new THEN host.text ELSE guest.text
           IN  /\ guest' = [text |-> t, date |-> host.date]
               /\ read' = IF t = host.text THEN "right" ELSE "wrong"
               /\ UNCHANGED <<host, now>>

Next == Save \/ Restore \/ Look
Spec == Init /\ [][Next]_vars
ReadsTheHost == read # "wrong"
=============================================================================
