---- MODULE TwoFinishLines ----
\* One page of a file. A direct write goes past the page cache. Another part of the
\* file system (defragment, or a truncate that zeroes a tail) loads the page and marks it changed.
\* The disk never fails in this model.
EXTENDS Naturals
CONSTANTS WaitFor
\* WaitFor = "nothing" : do not look for direct writes (truncate before Nov 2026)
\*           "extent"  : wait until the write's extent record is gone (defragment today)
\*           "write"   : wait until the direct write has completely ended (truncate since Nov 2026)
VARIABLES dio, page, errflag, server, writes
vars == <<dio, page, errflag, server, writes>>
\* dio: "none", "flying" (data on its way, extent record exists),
\*      "landed" (data on disk, extent record gone, last step still to do)
Init == dio = "none" /\ page = "absent" /\ errflag = FALSE /\ server = "alive" /\ writes = 0
Start  == /\ server = "alive" /\ dio = "none" /\ writes < 3 /\ dio' = "flying" /\ page' = "absent"
          /\ writes' = writes + 1 /\ UNCHANGED <<errflag, server>>     \* start: write back and drop the page
Land   == dio = "flying" /\ dio' = "landed" /\ UNCHANGED <<page, errflag, server, writes>>
\* last step: drop the cached page. A changed page can not be dropped, so note an error for the next fsync.
Finish == /\ dio = "landed" /\ dio' = "none"
          /\ IF page = "changed" THEN errflag' = TRUE /\ page' = page ELSE page' = "absent" /\ errflag' = errflag
          /\ UNCHANGED <<server, writes>>
MayTouch == CASE WaitFor = "nothing" -> TRUE [] WaitFor = "extent" -> dio # "flying" [] OTHER -> dio = "none"
Touch  == MayTouch /\ page # "changed" /\ page' = "changed" /\ UNCHANGED <<dio, errflag, server, writes>>
Clean  == page = "changed" /\ page' = "clean" /\ UNCHANGED <<dio, errflag, server, writes>>
Fsync  == /\ server = "alive" /\ server' = IF errflag THEN "aborted" ELSE "alive"
          /\ errflag' = FALSE /\ UNCHANGED <<dio, page, writes>>
Next == Start \/ Land \/ Finish \/ Touch \/ Clean \/ Fsync
Spec == Init /\ [][Next]_vars
HealthyDiskNoAbort == server = "alive"
====
