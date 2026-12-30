------------------------------ MODULE QueueLimit ------------------------------
(* HAProxy backend queue with servers whose limit follows the backend's load.  *)
(* run[s]  requests running on server s      wait  requests in the backend queue *)
EXTENDS Integers
CONSTANTS Servers, MinConn, MaxConn, FullConn, Total,
          TakeOnArrival,   \* trial fix: the servers look at the queue when a request was queued
          TakeOnEnable     \* a server that comes up looks at the queue (missing before 8 Dec 2026)
VARIABLES run, wait, up, left
vars == <<run, wait, up, left>>

RECURSIVE Sum(_, _)
Sum(f, S) == IF S = {} THEN 0 ELSE LET x == CHOOSE x \in S : TRUE IN f[x] + Sum(f, S \ {x})
Max(a, b) == IF a > b THEN a ELSE b
Min(a, b) == IF a < b THEN a ELSE b

(* srv_dynamic_maxconn(): the limit for a number n of connections in the backend *)
Limit(n) == IF MinConn = MaxConn \/ n >= FullConn THEN MaxConn
            ELSE Max(MinConn, (n * MaxConn) \div FullConn)
Conns(r, w) == Sum(r, Servers) + w
Free(s, r, w, u) == u[s] /\ r[s] < Limit(Conns(r, w))

(* process_srv_queue(s) *)
RECURSIVE Take(_, _, _, _)
Take(s, r, w, u) == IF w > 0 /\ Free(s, r, w, u)
                    THEN Take(s, [r EXCEPT ![s] = @ + 1], w - 1, u) ELSE <<r, w>>
RECURSIVE TakeAll(_, _, _, _)
TakeAll(S, r, w, u) == IF S = {} THEN <<r, w>>
                       ELSE LET s == CHOOSE s \in S : TRUE
                                n == Take(s, r, w, u) IN TakeAll(S \ {s}, n[1], n[2], u)

Init == run = [s \in Servers |-> 0] /\ wait = 0 /\ left = Total
        /\ up \in [Servers -> BOOLEAN] /\ \E s \in Servers : up[s]

(* a request arrives. "if there's some queue, we know it's because all servers are full" *)
Arrive ==
  /\ left > 0 /\ left' = left - 1 /\ UNCHANGED up
  /\ \/ /\ wait = 0
        /\ \E s \in Servers : Free(s, run, wait + 1, up) /\ run' = [run EXCEPT ![s] = @ + 1]
        /\ wait' = 0
     \/ /\ wait > 0 \/ \A s \in Servers : ~Free(s, run, wait + 1, up)
        /\ LET n == IF TakeOnArrival THEN TakeAll(Servers, run, wait + 1, up) ELSE <<run, wait + 1>>
           IN run' = n[1] /\ wait' = n[2]

(* a request ends: only this server looks at the queue *)
Finish(s) ==
  /\ run[s] > 0 /\ UNCHANGED <<up, left>>
  /\ LET n == Take(s, [run EXCEPT ![s] = @ - 1], wait, up) IN run' = n[1] /\ wait' = n[2]

Enable(s) ==
  /\ ~up[s] /\ up' = [up EXCEPT ![s] = TRUE] /\ UNCHANGED left
  /\ LET n == IF TakeOnEnable THEN Take(s, run, wait, up') ELSE <<run, wait>> IN run' = n[1] /\ wait' = n[2]

Next == Arrive \/ \E s \in Servers : Finish(s) \/ Enable(s)
Spec == Init /\ [][Next]_vars

(* Nobody waits while a server has a free place. *)
NobodyWaitsForNothing == wait > 0 => \A s \in Servers : ~Free(s, run, wait, up)
=============================================================================
