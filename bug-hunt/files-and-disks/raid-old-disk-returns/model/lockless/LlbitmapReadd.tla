--------------------------- MODULE LlbitmapReadd ---------------------------
(* One 64 KiB chunk of a two-slot RAID1 with a lockless bitmap, and three     *)
(* disks that can fill the two slots.                                        *)
(* Source: Linux f69035c81d7, December 29, 2026.                             *)
(*   W1  raid1 write, both copies in flight      raid1.c, md.c md_clone_bio  *)
(*   W2  write done, barrier released            md-llbitmap.c end_write     *)
(*   D1  daemon tests mddev->degraded once       md_llbitmap_daemon_fn       *)
(*   D2  daemon waited for writes, Dirty->Clean  state_machine, Daemon       *)
(*   R1  re-add check: ev1 < events_cleared      md.c super_1_validate       *)
(*   R2  recovery skips a Clean chunk            llbitmap_start_sync         *)
EXTENDS Naturals, FiniteSets
CONSTANTS RaiseCleared,   \* TRUE: raise events_cleared when a bit goes Clean
          RecheckDaemon,  \* TRUE: daemon tests degraded again after the wait
          MaxWrites, MaxEvents
Disks == {"A", "B", "C"}
VARIABLES data,     \* data[d]  = number of the last write that is on disk d
          latest,   \* number of the last write the user was told is done
          member,   \* disks the array reads from (In_sync)
          left,     \* left[d] = events counter in the superblock of a removed disk
          bit,      \* "Clean", "Dirty" or "NeedSync"
          events, cleared,
          flight,   \* disks that a write in flight still has to reach
          daemon    \* "idle" or "waiting" (passed the degraded test)
vars == <<data, latest, member, left, bit, events, cleared, flight, daemon>>

Degraded == Cardinality(member) < 2
Init == /\ data = [d \in Disks |-> 0] /\ latest = 0 /\ member = {"A", "B"}
        /\ left = [d \in Disks |-> 0] /\ bit = "Clean" /\ events = 1 /\ cleared = 0
        /\ flight = {} /\ daemon = "idle"

W1 == /\ flight = {} /\ daemon = "idle" /\ latest < MaxWrites
      /\ flight' = member
      /\ bit' = IF Degraded THEN (IF bit = "Clean" THEN "NeedSync" ELSE bit)
                ELSE (IF bit = "Clean" THEN "Dirty" ELSE bit)
      /\ UNCHANGED <<data, latest, member, left, events, cleared, daemon>>
W2 == /\ flight # {}
      /\ latest' = latest + 1
      /\ data' = [d \in Disks |-> IF d \in flight THEN latest + 1 ELSE data[d]]
      /\ flight' = {}
      /\ UNCHANGED <<member, left, bit, events, cleared, daemon>>
D1 == /\ daemon = "idle" /\ bit = "Dirty" /\ ~Degraded
      /\ daemon' = "waiting"
      /\ UNCHANGED <<data, latest, member, left, bit, events, cleared, flight>>
D2 == /\ daemon = "waiting" /\ flight = {}
      /\ daemon' = "idle"
      /\ IF RecheckDaemon /\ Degraded THEN UNCHANGED <<bit, cleared>>
         ELSE /\ bit' = IF bit = "Dirty" THEN "Clean" ELSE bit
              /\ cleared' = IF RaiseCleared /\ ~Degraded THEN events ELSE cleared
      /\ UNCHANGED <<data, latest, member, left, events, flight>>
Leave(d) == /\ d \in member /\ Cardinality(member) = 2 /\ events < MaxEvents
            /\ member' = member \ {d} /\ flight' = flight \ {d}
            /\ left' = [left EXCEPT ![d] = events]
            /\ events' = events + 1
            /\ UNCHANGED <<data, latest, bit, cleared, daemon>>
\* A disk that was never in the array gets a full copy (conf->fullsync = 1).
AddNew(d) == /\ d \notin member /\ left[d] = 0 /\ Degraded /\ flight = {} /\ daemon = "idle"
             /\ events < MaxEvents
             /\ data' = [data EXCEPT ![d] = latest]
             /\ member' = member \cup {d}
             /\ bit' = IF bit = "NeedSync" THEN "Dirty" ELSE bit
             /\ events' = events + 1
             /\ UNCHANGED <<latest, left, cleared, flight, daemon>>
\* A disk that was in the array before: R1, then R2.
ReAdd(d) == /\ d \notin member /\ left[d] > 0 /\ Degraded /\ flight = {} /\ daemon = "idle"
            /\ events < MaxEvents
            /\ LET full == left[d] < cleared
                   copy == full \/ bit \in {"NeedSync", "Dirty"}
               IN data' = [data EXCEPT ![d] = IF copy THEN latest ELSE data[d]]
            /\ member' = member \cup {d}
            /\ bit' = IF bit = "NeedSync" THEN "Dirty" ELSE bit
            /\ events' = events + 1
            /\ UNCHANGED <<latest, left, cleared, flight, daemon>>
Next == W1 \/ W2 \/ D1 \/ D2 \/ \E d \in Disks : Leave(d) \/ AddNew(d) \/ ReAdd(d)
Spec == Init /\ [][Next]_vars
\* Every disk the array reads from holds the last write the user was told is done.
NoOldData == flight = {} => \A d \in member : data[d] = latest
=============================================================================
