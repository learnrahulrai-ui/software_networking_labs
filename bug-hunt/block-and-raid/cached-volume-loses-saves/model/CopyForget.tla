---- MODULE CopyForget ----
\* One block. A fast disk, a slow disk with volatile memory, and a list on
\* disk that says where the block lives.
\* Mode "cache": the block is saved on the fast disk, copied back, forgotten.
\* Mode "thin" : a known bug, fixed Dec 2019. New data goes to a new place on
\*               the data disk, then the list is committed.
CONSTANTS Mode, SaveFirst
VARIABLES fast, slowMem, slowDisk, listMem, listDisk, dirty, promised, up
vars == <<fast, slowMem, slowDisk, listMem, listDisk, dirty, promised, up>>

Init == /\ slowMem = "old" /\ slowDisk = "old" /\ up = TRUE
        /\ \/ Mode = "cache" /\ fast = "new" /\ listMem = "fast"
              /\ listDisk = "fast" /\ dirty = TRUE /\ promised = TRUE
           \/ Mode = "thin" /\ fast = "old" /\ listMem = "none"
              /\ listDisk = "none" /\ dirty = FALSE /\ promised = FALSE

\* The slow disk says "done" when the data is in its memory.
CopyBack == /\ up /\ Mode = "cache" /\ dirty /\ listMem = "fast"
            /\ slowMem' = fast /\ dirty' = FALSE
            /\ UNCHANGED <<fast, slowDisk, listMem, listDisk, promised, up>>
Forget   == /\ up /\ Mode = "cache" /\ ~dirty /\ listMem = "fast"
            /\ listMem' = "slow"
            /\ UNCHANGED <<fast, slowMem, slowDisk, listDisk, dirty, promised, up>>
WriteNew == /\ up /\ Mode = "thin" /\ listMem = "none"
            /\ slowMem' = "new" /\ listMem' = "slow"
            /\ UNCHANGED <<fast, slowDisk, listDisk, dirty, promised, up>>
\* Save the list. With SaveFirst the slow disk is told to save its memory first.
Commit   == /\ up /\ listDisk # listMem
            /\ slowDisk' = IF SaveFirst THEN slowMem ELSE slowDisk
            /\ listDisk' = listMem
            /\ promised' = (promised \/ Mode = "thin")
            /\ UNCHANGED <<fast, slowMem, listMem, dirty, up>>
Reuse    == /\ up /\ Mode = "cache" /\ listDisk = "slow" /\ fast = "new"
            /\ fast' = "other"
            /\ UNCHANGED <<slowMem, slowDisk, listMem, listDisk, dirty, promised, up>>
DiskSavesByItself == /\ up /\ slowDisk # slowMem /\ slowDisk' = slowMem
            /\ UNCHANGED <<fast, slowMem, listMem, listDisk, dirty, promised, up>>
PowerCut == /\ up /\ up' = FALSE /\ slowMem' = slowDisk /\ listMem' = listDisk
            /\ UNCHANGED <<fast, slowDisk, listDisk, dirty, promised>>
Next == CopyBack \/ Forget \/ WriteNew \/ Commit \/ Reuse \/ DiskSavesByItself \/ PowerCut
Spec == Init /\ [][Next]_vars

Read == CASE listMem = "fast" -> fast [] listMem = "slow" -> slowMem [] OTHER -> "old"
SyncedDataIsThere == promised => Read = "new"
====
