------------------------------- MODULE Alive -------------------------------
(* One file on an NFS server. A touches it to say "I am alive".            *)
(* B calls A dead when the file's date is older than LIMIT.                *)
EXTENDS Naturals
CONSTANTS LIMIT, LENDS, BELIEVES   \* LENDS: the server lends the date to A (NFS 4.2)
                                   \* BELIEVES: when B asks, the server takes A's newer date
VARIABLES server,   \* age of the file's date on the server
          a,        \* age of the date that A keeps
          lent,     \* A holds the file together with its date
          dead      \* B has called A dead
vars == <<server, a, lent, dead>>

Init == server = 0 /\ a = 0 /\ lent = FALSE /\ dead = FALSE

Open  == LENDS /\ ~lent /\ lent' = TRUE /\ a' = server /\ UNCHANGED <<server, dead>>
Touch == IF lent THEN a' = 0 /\ UNCHANGED <<server, lent, dead>>
                 ELSE server' = 0 /\ a' = 0 /\ UNCHANGED <<lent, dead>>
\* A is alive: time never moves on for longer than 1 without a touch
Tick  == a = 0 /\ a' = 1 /\ server < LIMIT + 1 /\ server' = server + 1 /\ UNCHANGED <<lent, dead>>
GiveBack == lent /\ lent' = FALSE /\ server' = a /\ UNCHANGED <<a, dead>>
Look  == LET seen == IF lent /\ BELIEVES /\ a < server THEN a ELSE server
         IN  dead' = (dead \/ seen > LIMIT) /\ server' = seen /\ UNCHANGED <<a, lent>>

Next == Open \/ Touch \/ Tick \/ GiveBack \/ Look
Spec == Init /\ [][Next]_vars

\* A is alive in every state of this model, so B must never call it dead.
AliveIsAlive == ~dead
=============================================================================
