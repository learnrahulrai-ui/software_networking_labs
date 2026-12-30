---------------------------- MODULE AutostashGc ----------------------------
(* One stash commit made by "git rebase --autostash", one unfinished rebase, *)
(* and "git gc" that runs by itself. Source: git b8df996a24, Dec 24, 2026.   *)
(*   Repack  git repack --cruft --cruft-expiration   builtin/pack-objects.c  *)
(*   Prune   git prune --expire                      reachable.c             *)
(*   Finish  git rebase --continue applies the stash sequencer.c             *)
EXTENDS Naturals
CONSTANTS RepackKnows,  \* TRUE: repack reads rebase-merge/autostash
          PruneKnows,   \* TRUE: prune reads rebase-merge/autostash (since Feb 2024)
          Expire,       \* age, in weeks, at which an unused object may go
          MaxAge
VARIABLES where,  \* "loose", "main", "cruft" or "gone": where the stash commit is
          age,    \* weeks since the stash was made
          gc,     \* "idle" or "repacked" (repack done, prune comes next)
          work    \* "stashed", "back" or "lost"
vars == <<where, age, gc, work>>
Init == where = "loose" /\ age = 0 /\ gc = "idle" /\ work = "stashed"
Week == /\ age < MaxAge /\ gc = "idle" /\ age' = age + 1 /\ UNCHANGED <<where, gc, work>>
Repack == /\ gc = "idle" /\ work = "stashed" /\ gc' = "repacked"
          /\ where' = CASE where = "gone" -> "gone"
                        [] RepackKnows -> "main"
                        [] age < Expire -> "cruft"        \* packed as "not used, still young"
                        [] where = "loose" -> "loose"     \* too old for the cruft pack, prune decides
                        [] OTHER -> "gone"                \* old pack deleted, not copied to the new one
          /\ UNCHANGED <<age, work>>
Prune == /\ gc = "repacked" /\ gc' = "idle"
         /\ where' = IF where = "loose" /\ age >= Expire /\ ~PruneKnows THEN "gone" ELSE where
         /\ UNCHANGED <<age, work>>
Finish == /\ work = "stashed" /\ gc = "idle"
          /\ work' = IF where = "gone" THEN "lost" ELSE "back"
          /\ UNCHANGED <<where, age, gc>>
Next == Week \/ Repack \/ Prune \/ Finish
Spec == Init /\ [][Next]_vars
WorkComesBack == work # "lost"
=============================================================================
