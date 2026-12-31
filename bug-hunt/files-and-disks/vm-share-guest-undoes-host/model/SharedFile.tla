----------------------------- MODULE SharedFile -----------------------------
(* One file on the host, shared with a guest over 9p, cache=mmap.          *)
(* A guest program holds the file open the whole time, so the guest keeps  *)
(* its copy. The file is one page with two places: place 1 has text from   *)
(* the start, place 2 lies behind the end until somebody adds a line.      *)
EXTENDS Naturals
CONSTANT CHECKS     \* TRUE: open and stat drop the copy when the host changed the file
VARIABLES host,     \* the host's file: size and two places
          copy,     \* the guest's page: two places
          gsize,    \* the size the guest believes
          edited, added,   \* what the host has done
          seen      \* what a guest program read last from place 2
vars == <<host, copy, gsize, edited, added, seen>>

Init == /\ host = [size |-> 1, p1 |-> "old", p2 |-> "zero"]
        /\ copy = [p1 |-> "old", p2 |-> "zero"] /\ gsize = 1
        /\ edited = FALSE /\ added = FALSE /\ seen = "nothing"

HostEdits == ~edited /\ edited' = TRUE /\ host' = [host EXCEPT !.p1 = "host"] /\ UNCHANGED <<copy, gsize, added, seen>>
HostAdds  == ~added /\ host.size = 1 /\ added' = TRUE /\ host' = [host EXCEPT !.size = 2, !.p2 = "host"]
             /\ UNCHANGED <<copy, gsize, edited, seen>>

Fresh == IF CHECKS THEN [p1 |-> host.p1, p2 |-> host.p2] ELSE copy

\* stat: the guest learns the size. The page stays.
Stat == gsize' = host.size /\ copy' = Fresh /\ UNCHANGED <<host, edited, added, seen>>
\* tail -f: read what the size says is there
ReadEnd == gsize = 2 /\ seen' = copy.p2 /\ UNCHANGED <<host, copy, gsize, edited, added>>
\* another guest program opens the file and changes place 2 (in place when it is there, else it adds a line).
\* The whole page goes back to the host.
GuestWrites == LET c == [Fresh EXCEPT !.p2 = "guest"]
               IN  /\ ~(CHECKS /\ host.size = 2)       \* with the check the line goes behind the host's: place 3, not in this model
                   /\ copy' = c /\ gsize' = 2 /\ host' = [size |-> 2, p1 |-> c.p1, p2 |-> c.p2]
                   /\ UNCHANGED <<edited, added, seen>>

Next == HostEdits \/ HostAdds \/ Stat \/ ReadEnd \/ GuestWrites
Spec == Init /\ [][Next]_vars

EditStays == edited => host.p1 = "host"     \* what the host changed stays changed
LineStays == added => host.p2 = "host"      \* what the host added stays there
NoZeros   == seen # "zero"                  \* a guest never reads zero bytes that nobody wrote
=============================================================================
