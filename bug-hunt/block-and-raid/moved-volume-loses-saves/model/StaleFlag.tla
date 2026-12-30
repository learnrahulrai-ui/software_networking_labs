---- MODULE StaleFlag ----
\* A top volume (encryption) on a lower volume on a disk.
\* Each layer has a flag: does anything below me hold data in volatile memory?
\* A sync is thrown away by the first layer whose flag says no.
EXTENDS Naturals
CONSTANTS DiskA, DiskB, TellTop   \* each disk: "volatile" or "safe"
VARIABLES disk, low, top, mem, media, promised, up
vars == <<disk, low, top, mem, media, promised, up>>
Kind(d) == IF d = "A" THEN DiskA ELSE DiskB
Init == /\ disk = "A" /\ low = DiskA /\ top = DiskA
        /\ mem = 0 /\ media = 0 /\ promised = 0 /\ up = TRUE
\* Write version v: a safe disk stores it at once.
Write == /\ up /\ mem < 2 /\ mem' = mem + 1
         /\ media' = IF Kind(disk) = "safe" THEN mem + 1 ELSE media
         /\ UNCHANGED <<disk, low, top, promised, up>>
Sync  == /\ up /\ promised' = mem
         /\ media' = IF top = "volatile" /\ low = "volatile" THEN mem ELSE media
         /\ UNCHANGED <<disk, low, top, mem, up>>
\* The move copies the data, makes it safe, and gives the lower volume a new table.
Move  == /\ up /\ disk = "A" /\ disk' = "B" /\ low' = DiskB /\ media' = mem
         /\ top' = IF TellTop THEN DiskB ELSE top
         /\ UNCHANGED <<mem, promised, up>>
\* What the control run did: load the same table on the top volume again.
ReloadTop == /\ up /\ TellTop /\ top' = low /\ UNCHANGED <<disk, low, mem, media, promised, up>>
PowerCut == /\ up /\ up' = FALSE /\ mem' = media /\ UNCHANGED <<disk, low, top, media, promised>>
Next == Write \/ Sync \/ Move \/ ReloadTop \/ PowerCut
Spec == Init /\ [][Next]_vars
SyncedDataIsThere == mem >= promised
====
