----------------------------- MODULE MovedFile -----------------------------
(* One file with one block. A defragmenter moves it. A program saves to it   *)
(* and is told "saved". The power can fail at any moment.                    *)
(* TellFsync = FALSE is the code as it is. TRUE is the trial fix.            *)
EXTENDS Naturals
CONSTANTS TellFsync,   \* does the move write its journal step number into the file?
          Call         \* "fdatasync" or "fsync"
VARIABLES disk,        \* disk[p]: content of place p, 1 = old place, 2 = new place
          mapDisk,     \* where the file is, as written on the disk (journal committed)
          mapMem,      \* where the file is, in memory
          run,         \* number of the journal step that is open now
          done,        \* number of the last journal step that is safely on disk
          dataTid,     \* i_datasync_tid: step that fdatasync() must wait for
          syncTid,     \* i_sync_tid: step that fsync() must wait for
          pc, mover, told
vars == <<disk, mapDisk, mapMem, run, done, dataTid, syncTid, pc, mover, told>>

Init == /\ disk = [p \in 1..2 |-> IF p = 1 THEN "old" ELSE "junk"]
        /\ mapDisk = 1 /\ mapMem = 1 /\ run = 5 /\ done = 4 /\ dataTid = 3 /\ syncTid = 3
        /\ pc = "start" /\ mover = "todo" /\ told = FALSE

\* EXT4_IOC_MOVE_EXT: copy, then swap the places inside the open journal step
Move == /\ mover = "todo" /\ pc = "start" /\ mover' = "moved"
        /\ disk' = [disk EXCEPT ![2] = "old"] /\ mapMem' = 2
        /\ dataTid' = IF TellFsync THEN run ELSE dataTid
        /\ syncTid' = IF TellFsync THEN run ELSE syncTid
        /\ UNCHANGED <<mapDisk, run, done, pc, told>>

\* write(): the block has a place already, so no new place is needed. Only the time stamp goes to the journal.
Write == /\ pc = "start" /\ pc' = "written" /\ syncTid' = run
         /\ UNCHANGED <<disk, mapDisk, mapMem, run, done, dataTid, mover, told>>
\* first half of both calls: the data goes to its place
Data == /\ pc = "written" /\ pc' = "wait" /\ disk' = [disk EXCEPT ![mapMem] = "NEW"]
        /\ UNCHANGED <<mapDisk, mapMem, run, done, dataTid, syncTid, mover, told>>
\* the journal step is closed: every 5 seconds, or because somebody waits for it
Commit == /\ done < run /\ run < 7 /\ done' = run /\ run' = run + 1 /\ mapDisk' = mapMem
          /\ UNCHANGED <<disk, mapMem, dataTid, syncTid, pc, mover, told>>
\* second half: wait for the step whose number is in the file, then say "saved"
Return == /\ pc = "wait" /\ done >= (IF Call = "fdatasync" THEN dataTid ELSE syncTid)
          /\ pc' = "end" /\ told' = TRUE
          /\ UNCHANGED <<disk, mapDisk, mapMem, run, done, dataTid, syncTid, mover>>

Next == Move \/ Write \/ Data \/ Commit \/ Return
Spec == Init /\ [][Next]_vars
\* If the power fails now, the file is read from the place that the disk knows.
SavedMeansSaved == told => disk[mapDisk] = "NEW"
=============================================================================
