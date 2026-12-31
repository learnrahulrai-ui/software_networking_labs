----------------------------- MODULE FrozenDate -----------------------------
(* One file on an NFS server. A client opens it and writes, the server runs a backup every night.          *)
(* The backup goes by the date in the server's inode: same date as in its list = "not changed", skip.      *)
EXTENDS Naturals
CONSTANTS StopsDates,          \* TRUE = since 6.18: while the client holds the delegation, a write does not touch the date
          Nights
VARIABLES data, date, clock,   \* on the server: version of the content, date of the file, time
          held,                \* the client holds the delegation, it answers for the dates
          clientDate,          \* the date that the client keeps
          copy, listed,        \* the backup: version it has, date in its list
          n
vars == <<data, date, clock, held, clientDate, copy, listed, n>>
Init == data = 1 /\ date = 1 /\ clock = 1 /\ held = FALSE /\ clientDate = 0 /\ copy = 1 /\ listed = 1 /\ n = 0
Open  == ~held /\ held' = TRUE /\ clientDate' = date /\ UNCHANGED <<data, date, clock, copy, listed, n>>
Write == held /\ clock < 4 /\ clock' = clock + 1 /\ data' = data + 1 /\ clientDate' = clock + 1
         /\ date' = (IF StopsDates THEN date ELSE clock + 1) /\ UNCHANGED <<held, copy, listed, n>>
\* the client closes, some time later it hands the delegation back, with its date
Close == held /\ held' = FALSE /\ date' = (IF clientDate > date THEN clientDate ELSE date) /\ UNCHANGED <<data, clock, clientDate, copy, listed, n>>
Backup == n < Nights /\ n' = n + 1 /\ UNCHANGED <<data, clock, held, clientDate>> /\ UNCHANGED date
          /\ (IF date # listed THEN copy' = data /\ listed' = date ELSE UNCHANGED <<copy, listed>>)
Next == Open \/ Write \/ Close \/ Backup \/ UNCHANGED vars
Spec == Init /\ [][Next]_vars
\* right after a backup, the copy is what the file was
BackupHasTheFile == [][n' = n + 1 => copy' = data']_vars
=============================================================================
