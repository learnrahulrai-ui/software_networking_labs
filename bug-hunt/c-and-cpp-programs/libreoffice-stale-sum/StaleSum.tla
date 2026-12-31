------------------------------ MODULE StaleSum ------------------------------
(* A sheet of 3 columns and 3 rows, and one sum over the block Ref.
   One step: delete a block of cells, and the cells to the right move left. *)
EXTENDS Integers, FiniteSets
CONSTANTS Rule      \* "moved": today, "deleted too": trial fix, "never": test of the model
VARIABLES cell, shown, dirty
vars == <<cell, shown, dirty>>
Cols == 1..3
Rows == 1..3
Blocks == {[c1 |-> a, c2 |-> b, r1 |-> c, r2 |-> d] : a \in Cols, b \in Cols, c \in Rows, d \in Rows}
Good(b) == b.c1 <= b.c2 /\ b.r1 <= b.r2
In(c, r, b) == c \in b.c1..b.c2 /\ r \in b.r1..b.r2
Meet(a, b) == \E c \in Cols, r \in Rows : In(c, r, a) /\ In(c, r, b)
Ref == [c1 |-> 1, c2 |-> 2, r1 |-> 1, r2 |-> 3]                \* =SUM(A1:B3)
Value(c, r) == IF <<c, r>> \in DOMAIN cell THEN cell[<<c, r>>] ELSE 0
RECURSIVE Add(_, _)
Add(f, S) == IF S = {} THEN 0 ELSE LET x == CHOOSE y \in S : TRUE IN f[x] + Add(f, S \ {x})
RefCells == {<<c, r>> \in Cols \X Rows : In(c, r, Ref)}
Sum(f) == Add(f, RefCells)
Init == /\ cell = [p \in Cols \X Rows |-> 2 ^ ((p[1] - 1) * 3 + p[2] - 1)]     \* every cell has its own power of 2
        /\ shown = Sum(cell) /\ dirty = FALSE
Moved(b) == [c1 |-> b.c2 + 1, c2 |-> 3, r1 |-> b.r1, r2 |-> b.r2]
Delete(b) == /\ Good(b)
             /\ ~(b.r1 = 1 /\ b.r2 = 3 /\ Meet(b, Ref))         \* then the sum's own range changes, and that is handled
             /\ cell' = [p \in Cols \X Rows |-> IF p[2] \in b.r1..b.r2 /\ p[1] >= b.c1
                                                 THEN (IF p[1] + b.c2 - b.c1 + 1 <= 3 THEN cell[<<p[1] + b.c2 - b.c1 + 1, p[2]>>] ELSE 0)
                                                 ELSE cell[p]]
             /\ dirty' = CASE Rule = "moved"       -> (b.c2 < 3 /\ Meet(Moved(b), Ref))
                           [] Rule = "deleted too" -> (Meet(b, Ref) \/ (b.c2 < 3 /\ Meet(Moved(b), Ref)))
                           [] Rule = "never"       -> FALSE
             /\ shown' = IF dirty' THEN Sum(cell') ELSE shown
Next == \E b \in Blocks : Delete(b)
Spec == Init /\ [][Next]_vars
ShownIsRight == shown = Sum(cell)
=============================================================================
