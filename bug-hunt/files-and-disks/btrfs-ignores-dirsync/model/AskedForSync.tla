---------------------------- MODULE AskedForSync ----------------------------
(* The user mounts a disk with "dirsync": every name change must be on the     *)
(* disk when the call returns. The upper layer stores the wish as a flag. The  *)
(* file system must read the flag. Two renames, a power cut at any moment.     *)
EXTENDS Naturals
CONSTANT ReadsFlag           \* does the file system read the flag? ext4, XFS, f2fs: yes. btrfs: no
VARIABLES mem, disk,         \* number of renames done in memory, and on the disk
          returned, pc       \* number of renames the program was told are done
vars == <<mem, disk, returned, pc>>
Init == mem = 0 /\ disk = 0 /\ returned = 0 /\ pc = "ready"
Change == pc = "ready" /\ mem < 2 /\ mem' = mem + 1 /\ pc' = "changed" /\ UNCHANGED <<disk, returned>>
Save == pc = "changed" /\ disk' = (IF ReadsFlag THEN mem ELSE disk) /\ pc' = "saved" /\ UNCHANGED <<mem, returned>>
Return == pc = "saved" /\ returned' = mem /\ pc' = "ready" /\ UNCHANGED <<mem, disk>>
Later == disk' = mem /\ UNCHANGED <<mem, returned, pc>>         \* the file system's own save, every 30 seconds
Next == Change \/ Save \/ Return \/ Later
Spec == Init /\ [][Next]_vars
DoneMeansSaved == disk >= returned
=============================================================================
