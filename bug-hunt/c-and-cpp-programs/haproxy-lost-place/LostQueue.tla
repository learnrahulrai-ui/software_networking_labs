------------------------------ MODULE LostQueue ------------------------------
(* HAProxy: a request finds all servers full, and is queued a moment later.     *)
(* pc: new -> full -> counted -> waiting -> run -> ended -> done                 *)
EXTENDS Integers, FiniteSets
CONSTANTS Servers, Short, Long, MaxConn,
          ReadySrv,   \* the repair of July / December 2024 (ready_srv)
          Shortcut,   \* September 2020: queue not empty and something runs => do not ask the servers
          LookAgain   \* trial fix
VARIABLES pc, on, ready
vars == <<pc, on, ready>>
Req == Short \cup Long
None == "none"

Running(s) == {r \in Req : pc[r] = "run" /\ on[r] = s}
Busy  == {r \in Req : pc[r] = "run"}
Wait  == {r \in Req : pc[r] = "waiting"}
QLen  == Cardinality({r \in Req : pc[r] \in {"counted", "waiting"}})
Free(s) == Cardinality(Running(s)) < MaxConn

Init == pc = [r \in Req |-> "new"] /\ on = [r \in Req |-> None] /\ ready = None

(* assign_server() *)
Check(r) ==
  /\ pc[r] = "new" /\ UNCHANGED ready
  /\ IF (Shortcut /\ QLen > 0 /\ Busy # {}) \/ \A s \in Servers : ~Free(s)
     THEN pc' = [pc EXCEPT ![r] = "full"] /\ UNCHANGED on
     ELSE \E s \in Servers : Free(s) /\ pc' = [pc EXCEPT ![r] = "run"] /\ on' = [on EXCEPT ![r] = s]

(* pendconn_add(): first the counter, then the tree *)
Count(r) == pc[r] = "full" /\ pc' = [pc EXCEPT ![r] = "counted"] /\ UNCHANGED <<on, ready>>
Insert(r) ==
  /\ pc[r] = "counted"
  /\ IF ReadySrv /\ ready # None /\ Running(ready) = {}
     THEN pc' = [pc EXCEPT ![r] = "run"] /\ on' = [on EXCEPT ![r] = ready] /\ ready' = None
     ELSE IF LookAgain /\ \E s \in Servers : Free(s)
     THEN \E s \in Servers : \E w \in Wait \cup {r} :
            /\ Free(s) /\ on' = [on EXCEPT ![w] = s] /\ UNCHANGED ready
            /\ pc' = [[pc EXCEPT ![r] = "waiting"] EXCEPT ![w] = "run"]
     ELSE pc' = [pc EXCEPT ![r] = "waiting"] /\ UNCHANGED on /\ ready' = IF ready # None THEN None ELSE ready

(* a short request ends: the place is given back, then the server looks at the queue *)
End(r) == r \in Short /\ pc[r] = "run" /\ pc' = [pc EXCEPT ![r] = "ended"] /\ UNCHANGED <<on, ready>>
Look(r) ==
  /\ pc[r] = "ended"
  /\ IF QLen > 0 /\ Wait # {} /\ Free(on[r])
     THEN \E w \in Wait : pc' = [[pc EXCEPT ![r] = "done"] EXCEPT ![w] = "run"]
                          /\ on' = [on EXCEPT ![w] = on[r]] /\ UNCHANGED ready
     ELSE /\ pc' = [pc EXCEPT ![r] = "done"] /\ UNCHANGED on
          /\ ready' = IF ReadySrv /\ QLen > 0 /\ Busy = {} /\ ready = None THEN on[r] ELSE ready

Next == \E r \in Req : Check(r) \/ Count(r) \/ Insert(r) \/ End(r) \/ Look(r)
Spec == Init /\ [][Next]_vars

(* Nothing moves any more except long requests, and still someone waits next to a free server. *)
Quiet == \A r \in Req : pc[r] \in {"new", "waiting", "done"} \/ (r \in Long /\ pc[r] = "run")
NobodyForgotten == ~(Quiet /\ Wait # {} /\ \E s \in Servers : Free(s))
(* The bad case: it stays so for every new request, as long as the long one runs. *)
NotAllStuck == ~(Quiet /\ Cardinality(Wait) >= 2 /\ \E s \in Servers : Free(s))
=============================================================================
