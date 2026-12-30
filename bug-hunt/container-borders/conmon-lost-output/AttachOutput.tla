---------------------------- MODULE AttachOutput ----------------------------
(* One container writes N numbered chunks to its stdout pipe.
   conmon (one thread, one loop) reads the pipe and sends each chunk to the
   attach socket. podman reads the socket and writes to the user's pipe.
   Mode = "block"  : conmon before 2026-12-03, a full socket stops the loop
   Mode = "drop"   : conmon since  2026-12-03, a full socket loses the chunk
   Mode = "pause"  : stop reading the container's pipe while the socket is
                     full, but keep the loop running
   Reads = TRUE    : podman keeps reading (a slow reader, not a dead one)
   Reads = FALSE   : podman never reads again                               *)
EXTENDS Naturals, Sequences
CONSTANTS N, PipeCap, SockCap, Mode, Reads
VARIABLES next,      \* next chunk the container will write
          pipe,      \* container's stdout pipe
          hand,      \* chunk conmon has read and not yet passed on (0 = none)
          sock,      \* attach socket
          out,       \* what the user's command received
          alive,     \* container is running
          noticed    \* conmon has seen the container's death
vars == <<next, pipe, hand, sock, out, alive, noticed>>

Init == next = 1 /\ pipe = <<>> /\ hand = 0 /\ sock = <<>> /\ out = <<>>
        /\ alive = TRUE /\ noticed = FALSE

CWrite == alive /\ next <= N /\ Len(pipe) < PipeCap
          /\ pipe' = Append(pipe, next) /\ next' = next + 1
          /\ UNCHANGED <<hand, sock, out, alive, noticed>>
(* The container ends when all is written, or someone kills it. *)
CExit  == alive /\ (next > N \/ ~Reads) /\ alive' = FALSE
          /\ UNCHANGED <<next, pipe, hand, sock, out, noticed>>

MRead  == hand = 0 /\ pipe # <<>>
          /\ hand' = Head(pipe) /\ pipe' = Tail(pipe)
          /\ UNCHANGED <<next, sock, out, alive, noticed>>
MSend  == hand # 0 /\ Len(sock) < SockCap
          /\ sock' = Append(sock, hand) /\ hand' = 0
          /\ UNCHANGED <<next, pipe, out, alive, noticed>>
MDrop  == Mode = "drop" /\ hand # 0 /\ Len(sock) = SockCap /\ hand' = 0
          /\ UNCHANGED <<next, pipe, sock, out, alive, noticed>>
(* The loop can look at the child's death only when it is not stuck in send. *)
MNotice == ~alive /\ ~noticed /\ (Mode = "block" => hand = 0)
          /\ noticed' = TRUE /\ UNCHANGED <<next, pipe, hand, sock, out, alive>>

PRead  == Reads /\ sock # <<>> /\ out' = Append(out, Head(sock)) /\ sock' = Tail(sock)
          /\ UNCHANGED <<next, pipe, hand, alive, noticed>>

Next == CWrite \/ CExit \/ MRead \/ MSend \/ MDrop \/ MNotice \/ PRead
Spec == Init /\ [][Next]_vars
        /\ WF_vars(CWrite) /\ WF_vars(CExit) /\ WF_vars(MRead) /\ WF_vars(MSend)
        /\ WF_vars(MDrop) /\ WF_vars(MNotice) /\ WF_vars(PRead)

(* The user's command gets chunks 1, 2, 3 ... with none missing. *)
NoHole == \A i \in 1..Len(out) : out[i] = i
(* conmon sees the container's death in the end. *)
DeathNoticed == <>noticed
(* A reader that keeps reading gets everything in the end. *)
AllArrives == Reads => <>(Len(out) = N)
=============================================================================
