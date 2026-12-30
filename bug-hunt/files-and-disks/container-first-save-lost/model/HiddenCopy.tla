----------------------------- MODULE HiddenCopy -----------------------------
(* A container changes a file that came with its image, for the first time.  *)
(* The container layer makes a hidden copy, gives it a name, and the program *)
(* saves to the copy. The power can fail at any moment.                      *)
EXTENDS Naturals
CONSTANTS NameCounts,  \* does the first name write its journal step into fdatasync's number? (trial fix)
          Call         \* "fdatasync" or "fsync"
VARIABLES copy,        \* content of the hidden copy on the disk: "junk", "old", "NEW"
          nameMem,     \* does the copy have its name, in memory?
          nameDisk,    \* does the copy have its name on the disk?
          run, done,   \* open journal step, last step on the disk
          dataTid, syncTid,   \* the steps that fdatasync() and fsync() must wait for
          pc, told
vars == <<copy, nameMem, nameDisk, run, done, dataTid, syncTid, pc, told>>
Init == /\ copy = "junk" /\ nameMem = FALSE /\ nameDisk = FALSE /\ run = 5 /\ done = 4
        /\ dataTid = 5 /\ syncTid = 5 /\ pc = "copying" /\ told = FALSE
\* the layer saves its copy before it gives it a name: this closes step 5
CopySaved == /\ pc = "copying" /\ done >= dataTid /\ copy' = "old" /\ pc' = "copied"
             /\ UNCHANGED <<nameMem, nameDisk, run, done, dataTid, syncTid, told>>
Name == /\ pc = "copied" /\ nameMem' = TRUE /\ pc' = "named" /\ syncTid' = run
        /\ dataTid' = IF NameCounts THEN run ELSE dataTid
        /\ UNCHANGED <<copy, nameDisk, run, done, told>>
\* the program's write and the first half of its save. The place exists already.
Save == /\ pc = "named" /\ copy' = "NEW" /\ pc' = "wait" /\ syncTid' = run
        /\ UNCHANGED <<nameMem, nameDisk, run, done, dataTid, told>>
Return == /\ pc = "wait" /\ done >= (IF Call = "fdatasync" THEN dataTid ELSE syncTid)
          /\ pc' = "end" /\ told' = TRUE /\ UNCHANGED <<copy, nameMem, nameDisk, run, done, dataTid, syncTid>>
Commit == /\ run < 8 /\ done' = run /\ run' = run + 1 /\ nameDisk' = nameMem
          /\ UNCHANGED <<copy, nameMem, dataTid, syncTid, pc, told>>
Next == CopySaved \/ Name \/ Save \/ Return \/ Commit
Spec == Init /\ [][Next]_vars
\* After a power cut the container sees the copy only if its name is on the disk. Without it: the image's old file.
Seen == IF nameDisk THEN copy ELSE "old"
SavedMeansSaved == told => Seen = "NEW"
=============================================================================
