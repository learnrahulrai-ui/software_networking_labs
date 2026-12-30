----------------------------- MODULE KillerScan -----------------------------
\* Two groups, A and B. Process P has a main thread and one worker thread.
\* Question: which processes does the memory killer of a group look at?
CONSTANTS ByMainThread,  \* TRUE: kernel of Dec 29, 2026.  FALSE: with the trial fix
          HideDying      \* TRUE: the older bug fixed by ff056011e9f (dying process not shown)
VARIABLES mainAt, mainRuns, workerAt, life
vars == <<mainAt, mainRuns, workerAt, life>>
Groups == {"A", "B"}

Init == mainAt = "A" /\ workerAt = "A" /\ mainRuns = TRUE /\ life = "runs"

\* the main thread calls pthread_exit(), the worker goes on
MainExits == /\ mainRuns /\ life = "runs" /\ mainRuns' = FALSE
             /\ UNCHANGED <<mainAt, workerAt, life>>
\* echo PID > g/cgroup.procs : threads that are exiting are skipped (cgroup_migrate_add_task)
Move(g) == /\ life = "runs" /\ workerAt' = g
           /\ mainAt' = IF mainRuns THEN g ELSE mainAt
           /\ UNCHANGED <<mainRuns, life>>
\* killed: no longer listed, but its memory is still there
Dies  == life = "runs"  /\ life' = "dying" /\ UNCHANGED <<mainAt, mainRuns, workerAt>>
Freed == life = "dying" /\ life' = "gone"  /\ UNCHANGED <<mainAt, mainRuns, workerAt>>
Next == MainExits \/ Dies \/ Freed \/ \E g \in Groups : Move(g)
Spec == Init /\ [][Next]_vars

Lives(g) == life /= "gone" /\ workerAt = g                     \* P's memory use goes to g
Seen(g)  == /\ life /= "gone"
            /\ ~(HideDying /\ life = "dying")
            /\ IF ByMainThread THEN mainAt = g ELSE workerAt = g
KillerSeesWhoLivesHere == \A g \in Groups : Seen(g) = Lives(g)
=============================================================================
