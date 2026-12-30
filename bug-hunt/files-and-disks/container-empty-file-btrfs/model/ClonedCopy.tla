----------------------------- MODULE ClonedCopy -----------------------------
(* A container touches a file that came with its image, for the first time.  *)
(* The container layer clones it: the copy shares the old blocks, no data is *)
(* written. The copy gets its name. Later somebody saves the FOLDER.         *)
(* btrfs: saving a folder writes the names of its files, and for a file that *)
(* was never saved it writes size 0. The real size follows with the next     *)
(* full save of the disk (every 30 seconds).                                 *)
EXTENDS Naturals
CONSTANTS SaveClone,   \* does the layer save the copy also when it was cloned? (trial fix)
          Way          \* "clone" or "copy"
VARIABLES sizeMem,     \* size of the copy in memory
          sizeDisk,    \* size of the copy that a power cut would leave
          nameMem, nameDisk,  \* does the copy have its name, in memory and on the disk?
          pc
vars == <<sizeMem, sizeDisk, nameMem, nameDisk, pc>>
Full == 2040
Init == sizeMem = 0 /\ sizeDisk = 0 /\ nameMem = FALSE /\ nameDisk = FALSE /\ pc = "start"
Fill == /\ pc = "start" /\ sizeMem' = Full
        /\ pc' = IF Way = "clone" /\ ~SaveClone THEN "ready" ELSE "filled"     \* clone: jumps over the save
        /\ UNCHANGED <<sizeDisk, nameMem, nameDisk>>
SaveCopy == pc = "filled" /\ sizeDisk' = sizeMem /\ pc' = "ready" /\ UNCHANGED <<sizeMem, nameMem, nameDisk>>
Name == pc = "ready" /\ nameMem' = TRUE /\ pc' = "named" /\ UNCHANGED <<sizeMem, sizeDisk, nameDisk>>
SaveFolder == nameMem /\ nameDisk' = TRUE /\ UNCHANGED <<sizeMem, sizeDisk, nameMem, pc>>   \* the size on the disk stays what it was
FullSave == sizeDisk' = sizeMem /\ nameDisk' = nameMem /\ UNCHANGED <<sizeMem, nameMem, pc>>
Next == Fill \/ SaveCopy \/ Name \/ SaveFolder \/ FullSave
Spec == Init /\ [][Next]_vars
\* After a power cut the container sees the copy if its name is on the disk, else the file of the image (2040 bytes).
Seen == IF nameDisk THEN sizeDisk ELSE Full
WholeAfterCut == Seen = Full
=============================================================================
