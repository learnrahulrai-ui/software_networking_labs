---------------------------- MODULE RemoveFrozen ----------------------------
\* Parent P has two child groups, C and D, and one task of its own.
\* C is frozen, its task is killed, and C is removed. When is P "frozen"?
EXTENDS Integers
CONSTANTS SkipRemoved,   \* FALSE: kernel of Dec 29, 2026.  TRUE: with the trial fix
          IgnoreOwn      \* TRUE: the older bug fixed by 4e381a1ef59 (own tasks not looked at)
VARIABLES cExists, cTask, cFlag, dFlag, ownFrozen, children, frozenChildren
vars == <<cExists, cTask, cFlag, dFlag, ownFrozen, children, frozenChildren>>

B(x) == IF x THEN 1 ELSE 0

Init == /\ cExists = TRUE  /\ cTask = "frozen" /\ cFlag = TRUE
        /\ dFlag = FALSE   /\ ownFrozen = FALSE
        /\ children = 2    /\ frozenChildren = 1

\* echo 1 > C/cgroup.kill : the task wakes up to die, C is not frozen any more
Kill   == /\ cTask = "frozen" /\ cTask' = "dying" /\ cFlag' = FALSE
          /\ frozenChildren' = frozenChildren - 1
          /\ UNCHANGED <<cExists, dFlag, ownFrozen, children>>
\* do_exit(): signal->live drops to 0, cgroup.procs does not show the task any more
Hide   == /\ cTask = "dying" /\ cTask' = "hidden"
          /\ UNCHANGED <<cExists, cFlag, dFlag, ownFrozen, children, frozenChildren>>
\* do_cgroup_task_dead(): last switch away from the task. C is now empty, so "all tasks frozen" holds
Gone   == /\ cTask = "hidden" /\ cTask' = "gone"
          /\ IF SkipRemoved /\ ~cExists
             THEN UNCHANGED <<cFlag, frozenChildren>>
             ELSE cFlag' = TRUE /\ frozenChildren' = frozenChildren + 1
          /\ UNCHANGED <<cExists, dFlag, ownFrozen, children>>
\* rmdir C : allowed as soon as cgroup.procs is empty
Rmdir  == /\ cExists /\ cTask \in {"hidden", "gone"} /\ cExists' = FALSE
          /\ children' = children - 1
          /\ frozenChildren' = frozenChildren - B(cFlag)
          /\ UNCHANGED <<cTask, cFlag, dFlag, ownFrozen>>
\* D and the parent's own task freeze and thaw at any time
FlipD  == /\ dFlag' = ~dFlag
          /\ frozenChildren' = frozenChildren + (IF dFlag THEN -1 ELSE 1)
          /\ UNCHANGED <<cExists, cTask, cFlag, ownFrozen, children>>
FlipOwn == /\ ownFrozen' = ~ownFrozen
           /\ UNCHANGED <<cExists, cTask, cFlag, dFlag, children, frozenChildren>>

Next == Kill \/ Hide \/ Gone \/ Rmdir \/ FlipD \/ FlipOwn
Spec == Init /\ [][Next]_vars

Says  == frozenChildren = children /\ (IgnoreOwn \/ ownFrozen)      \* what cgroup.events says
Truth == (cExists => cFlag) /\ dFlag /\ ownFrozen                    \* what is really so
SaysTheTruth == Says = Truth
=============================================================================
