----------------------------- MODULE OldDiskBack -----------------------------
(* Linux software RAID 1, default ("internal") write-intent bitmap.
   Source read: drivers/md/md.c, md-bitmap.c, raid1.c, commit f69035c81d7.

   Two slots. Disk A stays in slot 0. Disks B and C take turns in slot 1.
   The disk has Chunks chunks. A write puts a new version number in a chunk.

   needed[c]   the bitmap's mark: "slot 1 missed a write to chunk c"
   events      the array's event number, goes up when a disk comes or goes
   cleared     events_cleared: the event number written down when marks go away
   ev[d]       the event number a disk last saw (its own superblock)
   fullsync    conf->fullsync in raid1.c: copy everything, ignore the marks
   partial[d]  d left in the middle of a full copy.  Its superblock says so
               (MD_FEATURE_RECOVERY_OFFSET), so it never counts as old member

   Fix = FALSE  code as it is: only a write on a healthy array raises cleared
   Fix = TRUE   a rebuild that drops a mark raises cleared too            *)
EXTENDS Naturals, FiniteSets

CONSTANTS Chunks, MaxVer, MaxEvents, Fix

Disks == {"A", "B", "C"}

VARIABLES data, slot1, insync, needed, events, cleared, ev, fullsync,
          partial, pos, ver

vars == <<data, slot1, insync, needed, events, cleared, ev, fullsync,
          partial, pos, ver>>

None == "none"

Init ==
  /\ data = [d \in Disks |-> [c \in 1..Chunks |-> 0]]
  /\ slot1 = "B"  /\ insync = TRUE
  /\ needed = [c \in 1..Chunks |-> FALSE]
  /\ events = 1   /\ cleared = 1
  /\ ev = [d \in Disks |-> IF d = "C" THEN 0 ELSE 1]
  /\ partial = [d \in Disks |-> FALSE]
  /\ fullsync = FALSE /\ pos = 0 /\ ver = 0

Healthy == slot1 # None /\ insync

(* A write goes to A, and to slot 1 when that disk is in sync there or the
   rebuild has already passed the chunk.  md-bitmap.c bitmap_end_write.  *)
Write(c) ==
  /\ ver < MaxVer
  /\ ver' = ver + 1
  /\ LET both == slot1 # None /\ (insync \/ c < pos) IN
       data' = [d \in Disks |->
                 IF d = "A" \/ (both /\ d = slot1)
                 THEN [data[d] EXCEPT ![c] = ver + 1] ELSE data[d]]
  /\ IF Healthy
       THEN /\ cleared' = IF cleared < events THEN events ELSE cleared
            /\ needed' = needed
       ELSE /\ needed' = [needed EXCEPT ![c] = TRUE]
            /\ cleared' = cleared
  /\ UNCHANGED <<slot1, insync, events, ev, fullsync, partial, pos>>

(* mdadm --fail and --remove, or a cable that comes loose.
   raid1.c: a rebuild that stops half way leaves fullsync as it was.     *)
Leave ==
  /\ slot1 # None /\ events < MaxEvents
  /\ ev' = [ev EXCEPT !["A"] = events + 1]
  /\ events' = events + 1
  /\ slot1' = None /\ insync' = FALSE /\ pos' = 0
  /\ UNCHANGED <<data, needed, cleared, fullsync, partial, ver>>

(* mdadm --re-add / --add.  md.c super_1_validate:
     if (ev1 < events_cleared) return 0;    too old: a full copy
   raid1.c raid1_add_disk: full copy only when it is not an old member.  *)
Join(d) ==
  /\ slot1 = None /\ d \in {"B", "C"} /\ events < MaxEvents
  /\ LET oldMember == ev[d] > 0 /\ ev[d] >= cleared /\ ~partial[d] IN
       /\ fullsync' = (fullsync \/ ~oldMember)
       /\ partial' = [partial EXCEPT ![d] = (fullsync \/ ~oldMember)]
  /\ slot1' = d /\ insync' = FALSE /\ pos' = 1
  /\ events' = events + 1
  /\ ev' = [ev EXCEPT !["A"] = events + 1, ![d] = events + 1]
  /\ UNCHANGED <<data, needed, cleared, ver>>

(* One chunk of the rebuild.  raid1_sync_request + __bitmap_end_sync     *)
RebuildStep ==
  /\ slot1 # None /\ ~insync /\ pos \in 1..Chunks
  /\ IF fullsync \/ needed[pos]
       THEN data' = [data EXCEPT ![slot1][pos] = data["A"][pos]]
       ELSE data' = data
  /\ needed' = [needed EXCEPT ![pos] = FALSE]
  /\ cleared' = IF Fix /\ needed[pos] /\ cleared < events
                  THEN events ELSE cleared
  /\ pos' = pos + 1
  /\ UNCHANGED <<slot1, insync, events, ev, fullsync, partial, ver>>

RebuildDone ==
  /\ slot1 # None /\ ~insync /\ pos = Chunks + 1 /\ events < MaxEvents
  /\ insync' = TRUE /\ fullsync' = FALSE /\ pos' = 0
  /\ partial' = [partial EXCEPT ![slot1] = FALSE]
  /\ events' = events + 1
  /\ ev' = [ev EXCEPT !["A"] = events + 1, ![slot1] = events + 1]
  /\ UNCHANGED <<data, slot1, needed, cleared, ver>>

(* The machine restarts with only A in it: fullsync lives in memory only. *)
Restart ==
  /\ slot1 = None /\ fullsync
  /\ fullsync' = FALSE
  /\ UNCHANGED <<data, slot1, insync, needed, events, cleared, ev, partial,
                 pos, ver>>

Next ==
  \/ \E c \in 1..Chunks : Write(c)
  \/ Leave \/ \E d \in Disks : Join(d)
  \/ RebuildStep \/ RebuildDone \/ Restart

Spec == Init /\ [][Next]_vars

(* Two disks that both count as in sync hold the same data.              *)
SameData == Healthy => data["A"] = data[slot1]
=============================================================================
