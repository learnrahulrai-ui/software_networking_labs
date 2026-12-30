------------------------------ MODULE TwoReaders ------------------------------
(* Two threads read one UDP socket.  net/ipv4/udp.c __skb_recv_udp() and
   net/core/datagram.c __skb_wait_for_more_packets(), commit f69035c81d7.

   recvq    sk_receive_queue: where the network puts packets
   readerq  reader_queue: where a reader moves ALL of recvq in one go
   A reader that finds nothing goes to sleep.  Its last look before sleeping
   is at recvq only.

   Fix = FALSE  as it is
   Fix = TRUE   the last look covers readerq too                            *)
EXTENDS Naturals, Sequences

CONSTANTS Packets, Fix
Readers == {"X", "Y"}

VARIABLES recvq, readerq, pc, sent, waiting

vars == <<recvq, readerq, pc, sent, waiting>>

Init == /\ recvq = 0 /\ readerq = 0 /\ sent = 0
        /\ pc = [r \in Readers |-> "look"]
        /\ waiting = {}            (* on the socket's wait queue *)

(* The network adds a packet and wakes one waiter. *)
Arrive ==
  /\ sent < Packets
  /\ sent' = sent + 1 /\ recvq' = recvq + 1
  /\ \/ /\ waiting = {} /\ UNCHANGED <<pc, waiting>>
     \/ \E r \in waiting :
          /\ waiting' = waiting \ {r}
          /\ pc' = [pc EXCEPT ![r] = IF @ = "asleep" THEN "look" ELSE @]
  /\ UNCHANGED <<readerq>>

(* Both queues are looked at under the reader queue's lock. *)
Look(r) ==
  /\ pc[r] = "look"
  /\ IF readerq > 0
       THEN /\ readerq' = readerq - 1 /\ UNCHANGED recvq
            /\ pc' = [pc EXCEPT ![r] = "work"]
       ELSE IF recvq > 0
       THEN /\ readerq' = recvq - 1 /\ recvq' = 0
            /\ pc' = [pc EXCEPT ![r] = "work"]
       ELSE /\ UNCHANGED <<readerq, recvq>>
            /\ pc' = [pc EXCEPT ![r] = "queue"]
  /\ UNCHANGED <<sent, waiting>>

(* prepare_to_wait_exclusive() *)
Queue(r) ==
  /\ pc[r] = "queue"
  /\ waiting' = waiting \cup {r}
  /\ pc' = [pc EXCEPT ![r] = "lastlook"]
  /\ UNCHANGED <<recvq, readerq, sent>>

LastLook(r) ==
  /\ pc[r] = "lastlook"
  /\ IF recvq > 0 \/ (Fix /\ readerq > 0) \/ r \notin waiting
       THEN pc' = [pc EXCEPT ![r] = "look"] /\ waiting' = waiting \ {r}
       ELSE pc' = [pc EXCEPT ![r] = "asleep"] /\ UNCHANGED waiting
  /\ UNCHANGED <<recvq, readerq, sent>>

Next == Arrive \/ \E r \in Readers : Look(r) \/ Queue(r) \/ LastLook(r)

Spec == Init /\ [][Next]_vars

(* Bad: a reader sleeps, a packet waits, and nobody is on the way to it.
   A reader at "work" has a packet of its own and may keep it for long.   *)
NoSleepWithPacket ==
  ~ ( /\ readerq + recvq > 0
      /\ \E r \in Readers : pc[r] = "asleep"
      /\ \A r \in Readers : pc[r] \in {"asleep", "work"} )
=============================================================================
