------------------------------ MODULE OldPages ------------------------------
(* One file on the server, machines A and B. A has read it: A's pages hold text 1.                            *)
(* B saves text 2 and may rename the file. Then A opens it, by whatever name it has now, and reads.           *)
(* "mark" is A's note "my pages are old" (CIFS_INO_INVALID_MAPPING).                                          *)
EXTENDS Naturals
CONSTANT OpenLooksAtMark       \* TRUE = the trial fix: open() acts on the mark, too
VARIABLES srv, name,           \* on the server: which text, which name
          pages, mark, known,  \* on A: text in the pages, the mark, the name A knows this file by
          seen, step
vars == <<srv, name, pages, mark, known, seen, step>>
Init == srv = 1 /\ name = "f" /\ pages = 1 /\ mark = FALSE /\ known = "f" /\ seen = 0 /\ step = "B"
BSaves  == step = "B" /\ srv' = 2 /\ UNCHANGED <<name, pages, mark, known, seen, step>>
BRenames == step = "B" /\ name = "f" /\ name' = "g" /\ UNCHANGED <<srv, pages, mark, known, seen, step>>
BDone   == step = "B" /\ step' = "A finds the name" /\ UNCHANGED <<srv, name, pages, mark, known, seen>>
\* A knows the name: cifs_d_revalidate() asks the server, sets the mark if the date changed, and drops the pages if the mark is set
KnownName == step = "A finds the name" /\ name = known /\ step' = "A opens"
             /\ (IF srv # pages THEN pages' = 0 ELSE pages' = pages) /\ mark' = FALSE /\ UNCHANGED <<srv, name, known, seen>>
\* a new name: cifs_lookup() asks the server, finds the file's number among A's old files, sets the mark. Nothing more
NewName   == step = "A finds the name" /\ name # known /\ step' = "A opens"
             /\ mark' = (srv # pages) /\ known' = name /\ UNCHANGED <<srv, name, pages, seen>>
AOpens == step = "A opens" /\ step' = "A reads" /\ UNCHANGED <<srv, name, known, seen>>
          /\ (IF OpenLooksAtMark /\ mark THEN pages' = 0 /\ mark' = FALSE ELSE UNCHANGED <<pages, mark>>)
\* the server has just promised "nobody else changes it": read from the pages, ask the server only for what isn't there
AReads == step = "A reads" /\ step' = "end" /\ pages' = (IF pages = 0 THEN srv ELSE pages) /\ seen' = pages'
          /\ UNCHANGED <<srv, name, mark, known>>
Next == BSaves \/ BRenames \/ BDone \/ KnownName \/ NewName \/ AOpens \/ AReads \/ (step = "end" /\ UNCHANGED vars)
Spec == Init /\ [][Next]_vars
ReadsWhatTheServerHas == step = "end" => seen = srv
=============================================================================
