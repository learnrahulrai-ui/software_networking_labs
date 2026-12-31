------------------------------ MODULE SmbLock ------------------------------
(* Machine A changed a file under a file lock and unlocked. Its new data is still in its own memory.  *)
(* Machine B opens the file. The server first asks A to give up the right to keep writes ("break").   *)
(* A answers. Then the server lets B in. B locks and reads from the server.                           *)
EXTENDS Naturals
CONSTANTS WaitForData,     \* TRUE = the trial fix: A answers only when its data has arrived
          SaveFirst        \* TRUE = the program itself calls fsync before it unlocks
VARIABLES a,               \* what A's program does: "write", "unlock", "told"
          mem, wire, disk, \* newest version in A's memory / on the way / in the server
          brk,             \* the break: "none", "asked", "sent", "answered"
          b, got           \* B: "waits", "opening", "in", "done"; the version B read
vars == <<a, mem, wire, disk, brk, b, got>>
Init == a = "write" /\ mem = 0 /\ wire = 0 /\ disk = 0 /\ brk = "none" /\ b = "waits" /\ got = 0
Write   == a = "write"  /\ mem' = 1 /\ a' = "save" /\ UNCHANGED <<wire, disk, brk, b, got>>
Save    == a = "save"   /\ (IF SaveFirst THEN disk' = mem ELSE disk' = disk) /\ a' = "unlock" /\ UNCHANGED <<mem, wire, brk, b, got>>
Unlock  == a = "unlock" /\ a' = "told" /\ UNCHANGED <<mem, wire, disk, brk, b, got>>      \* kept local, nothing is sent
BOpen   == a = "told"   /\ b = "waits" /\ b' = "opening" /\ brk' = "asked" /\ UNCHANGED <<a, mem, wire, disk, got>>
Flush   == brk = "asked" /\ brk' = "sent" /\ wire' = mem /\ UNCHANGED <<a, mem, disk, b, got>>   \* filemap_fdatawrite: started, not finished
Arrive  == wire > disk /\ disk' = wire /\ UNCHANGED <<a, mem, wire, brk, b, got>>
Answer  == brk = "sent" /\ (WaitForData => disk = wire) /\ brk' = "answered" /\ UNCHANGED <<a, mem, wire, disk, b, got>>
BIn     == b = "opening" /\ brk = "answered" /\ b' = "in" /\ UNCHANGED <<a, mem, wire, disk, brk, got>>
BRead   == b = "in" /\ got' = disk /\ b' = "done" /\ UNCHANGED <<a, mem, wire, disk, brk>>
Next == Write \/ Save \/ Unlock \/ BOpen \/ Flush \/ Arrive \/ Answer \/ BIn \/ BRead \/ (b = "done" /\ UNCHANGED vars)
Spec == Init /\ [][Next]_vars
SeesTheChange == b = "done" => got = 1
=============================================================================
