----------------------------- MODULE FlipOrder -----------------------------
(* A photo has pixels and an orientation mark. The viewer first applies the
   mark ("auto"), then what the user does ("trans"). When it saves, it makes
   1 change out of both, applies it to the pixels and resets the mark.
   A change is a function: which old corner lands in corner c.
   Corners: 1 top left, 2 top right, 3 bottom right, 4 bottom left. *)
EXTENDS Naturals
CONSTANT Mode       \* "today" or "fixed"

Corner == 1..4
Same  == [c \in Corner |-> c]
Right == [c \in Corner |-> ((c + 2) % 4) + 1]      \* a quarter turn clockwise
FlipH == [c \in Corner |-> <<2, 1, 4, 3>>[c]]
FlipV == [c \in Corner |-> <<4, 3, 2, 1>>[c]]

\* First a, then b.
Then(a, b) == [c \in Corner |-> a[b[c]]]
Twice(a) == Then(a, a)

\* The 8 marks: what the viewer has to do so that the photo stands upright.
Mark == << Same, FlipH, Twice(Right), FlipV,
           Then(FlipH, Then(Right, Twice(Right))), Right,
           Then(FlipH, Right), Then(Right, Twice(Right)) >>

VARIABLES mark,     \* 1..8, 6 and 8 are phones held upright
          trans,    \* what the user has done so far
          screen,   \* what the user sees
          file,     \* what any program shows after the save
          steps
vars == <<mark, trans, screen, file, steps>>

Init == /\ mark \in 1..8
        /\ trans = Same
        /\ screen = Mark[mark]
        /\ file = screen
        /\ steps = 0

\* Each click changes the picture that is on the screen.
Click(t) == /\ steps < 3
            /\ steps' = steps + 1
            /\ trans' = Then(trans, t)
            /\ screen' = Then(screen, t)
            /\ UNCHANGED <<mark, file>>

Save == /\ steps \in 1..3
        /\ steps' = 9
        /\ file' = IF Mode = "today" THEN Then(trans, Mark[mark])
                                     ELSE Then(Mark[mark], trans)
        /\ UNCHANGED <<mark, trans, screen>>

Next == (\E t \in {Right, Then(Right, Twice(Right)), FlipH, FlipV}: Click(t)) \/ Save
Spec == Init /\ [][Next]_vars

\* The file shows what was on the screen.
SavedAsSeen == steps = 9 => file = screen
\* Why it was not noticed: photos without a mark, or only turns and no mirror.
PlainIsRight == (steps = 9 /\ mark = 1) => file = screen
TurnsAreRight == (steps = 9 /\ mark \in {1, 3, 6, 8} /\ trans \in {Right, Twice(Right), Then(Right, Twice(Right))})
                   => file = screen
=============================================================================
