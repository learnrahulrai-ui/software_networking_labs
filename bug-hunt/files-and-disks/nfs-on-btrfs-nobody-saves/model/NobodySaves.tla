----------------------------- MODULE NobodySaves -----------------------------
(* A program on machine A renames a file on a shared folder of machine B.     *)
(* Then it asks for the folder to be saved. Three layers, each trusts another. *)
EXTENDS Naturals
CONSTANTS FsHook,      \* does the server's file system do the save when the NFS server asks for it?
          ClientAsks   \* does the client pass on the program's "save this folder"? (Linux: no)
VARIABLES mem,         \* name of the file in the server's memory: "old", "new"
          disk,        \* name of the file on the server's disk
          pc, told
vars == <<mem, disk, pc, told>>
Init == mem = "old" /\ disk = "old" /\ pc = "start" /\ told = FALSE
Rename == pc = "start" /\ mem' = "new" /\ pc' = "server asks" /\ UNCHANGED <<disk, told>>        \* client sends RENAME, server does it in memory
Hook == /\ pc = "server asks" /\ disk' = (IF FsHook THEN mem ELSE disk) /\ pc' = "answered"      \* the NFS server asks its file system to save
        /\ UNCHANGED <<mem, told>>
SaveFolder == /\ pc = "answered" /\ disk' = (IF ClientAsks THEN mem ELSE disk) /\ pc' = "end"     \* program: fsync(folder)
              /\ told' = TRUE /\ UNCHANGED mem
Later == disk' = mem /\ UNCHANGED <<mem, pc, told>>                                              \* the file system's own save, every 30 seconds
Next == Rename \/ Hook \/ SaveFolder \/ Later
Spec == Init /\ [][Next]_vars
\* At any moment the server's power may fail. Then only "disk" is left.
SavedMeansSaved == told => disk = "new"
=============================================================================
