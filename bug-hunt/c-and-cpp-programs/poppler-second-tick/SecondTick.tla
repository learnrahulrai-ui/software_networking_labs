----------------------------- MODULE SecondTick -----------------------------
\* One form field with several boxes, for example the same Yes/No question on 2 pages.
\* The file keeps the answer twice: as the VALUE of the field, and as the PICTURE of each box.
EXTENDS Naturals, Sequences

CONSTANTS On,     \* On[i]: the name of box i when it is ticked
          Mode    \* "today", "fixed", or "one" (only the clicked box gets a new picture: the old text field fault, poppler issue 234)

VARIABLES value, picture
vars == <<value, picture>>
Boxes == 1..Len(On)

Init == value = "Off" /\ picture = [i \in Boxes |-> "Off"]

\* Today's loop goes through the boxes in order and may leave early.
RECURSIVE Walk(_, _, _, _, _)
Walk(i, new, pic, curFound, newFound) ==
  IF i > Len(On) THEN pic
  ELSE LET isCur == On[i] = value
           p1 == IF isCur THEN [pic EXCEPT ![i] = "Off"] ELSE pic
       IN IF isCur /\ new = "Off" THEN p1                         \* first early way out
          ELSE LET isNew == On[i] = new
                   p2 == IF isNew THEN [p1 EXCEPT ![i] = new] ELSE p1
                   c == curFound \/ isCur
                   n == newFound \/ isNew
               IN IF c /\ n THEN p2                               \* second early way out
                  ELSE Walk(i + 1, new, p2, c, n)

Set(i, new) ==
  /\ value' = new
  /\ picture' = CASE Mode = "today" -> Walk(1, new, picture, FALSE, FALSE)
                  [] Mode = "fixed" -> [j \in Boxes |-> IF On[j] = new THEN new ELSE "Off"]
                  [] Mode = "one"   -> [picture EXCEPT ![i] = new]

\* A click ticks the box, or unticks it when the program thinks it is ticked. The program asks the value, not the picture.
Click(i) == IF value = On[i] THEN Set(i, "Off") ELSE Set(i, On[i])
Next == \E i \in Boxes : Click(i)
Spec == Init /\ [][Next]_vars

\* What the reader of the paper sees is what the field says.
SameAnswer == \A i \in Boxes : picture[i] = IF On[i] = value THEN value ELSE "Off"
=============================================================================
