------------------------------ MODULE FatRename ------------------------------
(* FAT: the size and the place of a file are written in the folder, next to   *)
(* the name. "mv a b" makes a new line in the folder and deletes the old one. *)
(* The new line starts empty. The file fills it in later, on its own.         *)
EXTENDS Naturals
CONSTANT FillAtOnce        \* does the rename fill the new line itself? (trial fix)
Whole == 39000
VARIABLES mem, disk,       \* the folder's lines, in memory and on the disk: size under each name, 0 = empty, -1 = no line
          filled,          \* has the file filled its new line?
          pc, told
vars == <<mem, disk, filled, pc, told>>
No == 0 - 1
Init == mem = [a |-> Whole, b |-> No] /\ disk = mem /\ filled = TRUE /\ pc = "start" /\ told = FALSE
Rename == /\ pc = "start" /\ mem' = [a |-> No, b |-> IF FillAtOnce THEN Whole ELSE 0] /\ filled' = FillAtOnce
          /\ pc' = "renamed" /\ UNCHANGED <<disk, told>>
FileFills == ~filled /\ mem' = [mem EXCEPT !.b = Whole] /\ filled' = TRUE /\ UNCHANGED <<disk, pc, told>>   \* the file's own turn, up to 30 seconds later
FolderSave == pc = "renamed" /\ disk' = mem /\ pc' = "end" /\ told' = TRUE /\ UNCHANGED <<mem, filled>>    \* fsync(folder)
Flusher == disk' = mem /\ UNCHANGED <<mem, filled, pc, told>>                                             \* the kernel writes old blocks by itself
Next == Rename \/ FileFills \/ FolderSave \/ Flusher
Spec == Init /\ [][Next]_vars
\* A power cut at any moment: the file must be whole under one of its names.
FileSurvives == disk.a = Whole \/ disk.b = Whole
\* After the folder was saved, it must be whole under the new name.
SavedMeansSaved == told => disk.b = Whole
=============================================================================
