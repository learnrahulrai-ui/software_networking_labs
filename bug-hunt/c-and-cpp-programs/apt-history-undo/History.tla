---- MODULE History ----
(* One package, written down in a log at each change. "Rollback" and "undo" read the log.
   v = installed version, 0 = not installed.
   ReinstallMeans: "remove" (apt today) or "stay" (fixed)
   UpgradeGoesTo:  "current" (apt today: first version of the turned entry) or "candidate" (fixed)
   MapKeeps:       "oldest" (apt) or "newest" (a mistake put in on purpose, to see that the model can find one) *)
EXTENDS Integers, Sequences
CONSTANTS ReinstallMeans, UpgradeGoesTo, MapKeeps, Max
VARIABLES v, log, old, back, ok
vars == <<v, log, old, back, ok>>
Init == v = 0 /\ log = <<>> /\ old = <<>> /\ back = FALSE /\ ok = TRUE
Do(kind, cur, cand, new) == /\ ~back /\ Len(log) < Max
  /\ log' = Append(log, [kind |-> kind, cur |-> cur, cand |-> cand]) /\ old' = Append(old, v) /\ v' = new /\ UNCHANGED <<back, ok>>
Install   == v = 0 /\ \E n \in 1..3 : Do("Install", n, 0, n)
Reinstall == v > 0 /\ Do("Reinstall", v, 0, v)
Upgrade   == v > 0 /\ \E n \in (v+1)..3 : Do("Upgrade", v, n, n)
Remove    == v > 0 /\ Do("Remove", v, 0, 0)
(* InvertChange() and AppendChange() in apt-private/private-history.cc *)
Invert(c) == CASE c.kind = "Install"   -> [kind |-> "Remove", cur |-> c.cur, cand |-> 0]
               [] c.kind = "Reinstall" -> [kind |-> IF ReinstallMeans = "remove" THEN "Remove" ELSE "Reinstall", cur |-> c.cur, cand |-> 0]
               [] c.kind = "Upgrade"   -> [kind |-> "Downgrade", cur |-> c.cand, cand |-> c.cur]
               [] c.kind = "Remove"    -> [kind |-> "Install", cur |-> c.cur, cand |-> 0]
Target(c) == IF c.kind = "Remove" THEN 0 ELSE IF c.kind = "Downgrade" /\ UpgradeGoesTo = "candidate" THEN c.cand ELSE c.cur
(* go back to the state right after transaction k. k = Len(log) - 1 is the same as undoing the last one *)
Rollback == /\ ~back /\ Len(log) > 0 /\ \E k \in 0..(Len(log) - 1) :
              LET c == IF MapKeeps = "oldest" THEN log[k+1] ELSE log[Len(log)] IN
              /\ v' = Target(Invert(c)) /\ ok' = (v' = old[k+1]) /\ back' = TRUE /\ UNCHANGED <<log, old>>
Next == Install \/ Reinstall \/ Upgrade \/ Remove \/ Rollback
Spec == Init /\ [][Next]_vars
BackAsItWas == ok
====
