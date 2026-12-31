# LibreOffice Calc: delete a cell inside a sum, and the total stays wrong

Status: **reproduced with Ubuntu 26.04 LTS as it comes** (LibreOffice 26.2.7) and with 24.2.7. The newest source (68f5a20, Dec 30, 2026)
has the same lines. It was not built here, so the small fix is written but **not tried**. No earlier report found, but the project's own
bug list could not be searched.

## See it by hand, 1 minute

1. New spreadsheet. Type 10, 20, 30, 40, 50, 60 into A1 to A6, and 1 to 6 into B1 to B6.
2. In A8 type `=SUM(A1:A6)`. It shows 210.
3. Click A3. Sheet, Delete Cells, "Shift cells left", OK.
4. Column A is now 10, 20, 3, 40, 50, 60. That makes 183. **A8 still shows 210.**

![The Delete Cells window](pictures/1-delete-cells.png)
![April is gone, the total is still 210. Right is 168](pictures/2-total-stays-210.png)

These 2 pictures are the real window, used with mouse and keyboard. April's 42 was deleted with "Shift cells left". The right total is 168.

F9 does not help. Data, Calculate, Recalculate Hard does, or changing a cell of the range.

**Saved files:** ODS, XLSX and CSV all get the 210. LibreOffice opens the ODS file again with the right 168, but the **XLSX file again with 210**.
So in XLSX the wrong total stays.
A CSV file saved in this moment has 210 in it.

The other direction: a row with its total at the end, `=SUM(A1:F1)` in G1. Click C1, Delete Cells, "Shift cells up".

| what is summed | cell deleted | shown | right |
|---|---|---|---|
| list with the total below it | A3, shift left | 210 | 183 |
| the same list | A3, shift up | 180 | 180 |
| row with the total at its end | C1, shift up | 621 | 721 |
| the same row | C1, shift left | 518 | 518 |
| block A1:B6 | B5:B6, shift up | 231 | 220 |
| `=AVERAGE(A1:A6)` | A3, shift left | 35 | 30.5 |

## Two beliefs about "what changed"

After a delete, each formula is asked: did your numbers change? The answer is in `ScTokenArray::AdjustReferenceOnShift()`.

- **The one who asks about the cells that move:** "Part of the referenced range is being shifted. This will change the values of
  the range." It looks only at the block that moves into the hole.
- **The one who asks about the deleted cells** (`shrinkRange()`): wants to know if the range becomes shorter. If the hole covers only some of
  the rows, it says "Deleted range is only partially overlapping. Bail out", which means: the range keeps its size.

The second answer is true for the size, and is taken as true for the numbers. If the moving block lies beside the range, nobody says
that a number changed.

## Steps

`=SUM(A1:A6)`, delete A3, shift left.

| Step | question | answer |
|---|---|---|
| 1 | is the whole range deleted? A3 against A1:A6 | no |
| 2 | does the range get shorter? only 1 of 6 rows is hit | no, `UNMODIFIED` |
| 3 | does the moving block (B3 to the end of row 3) touch A1:A6? | no |
| 4 | did a number change? | **no**, the old total stays |

With "shift up" step 3 is about A4 and everything below. That touches the range, so the total is worked out again.

## The rule was tested

`random-deletes.py`: random blocks, sums and deletes. The rule says when a total will be stale: the hole touches the range, the range keeps its
size, and the moving block does not touch it. 18,240 tries on 26.2.7:

- 667 wrong totals. 659 of them were named by the rule before.
- The 8 others and 16 false alarms are cases where the cell with the total was moved by the same delete.
- Insert Cells: no wrong total.

## Who meets it

Everybody who uses Delete Cells inside a table with totals, with default settings. "Shift cells up" on a row total and "Shift cells left" on
a column total are both hit every time, if the total was on the screen before. Deleting whole rows or columns is right. Nobody has
counted how often people use Delete Cells. The wrong number gives no sign.

## Checked

- The real window of 26.2.7 on Ubuntu 26.04, with mouse and keyboard: Delete Cells, Shift cells left, F9, Recalculate Hard.
- Saving as ODS, XLSX and CSV after the delete, and opening the file again, by a script in 26.2.7.
- 7 cases by `sum.py` in 2 versions, 18,240 random ones in 26.2.7.
- The model (`StaleSum.tla`): today's rule breaks after 1 delete, the fixed one holds in 1,016 states, "never ask" is caught.
- 4 web searches: nothing about this. A list of 133 LibreOffice bugs that somebody published on GitHub on Dec 30 and 31, 2026 does not have it.

## Not checked

- **bugs.documentfoundation.org and ask.libreoffice.org turned the reader away**, so the project's own reports were not searched. Do that first.
- What Microsoft Excel shows for the saved XLSX file.
- When the fault began. The first version that has it was not tried. From the history: the mark "a number changed" is from Jul 18, 2013
  (53e899b5638), and the answer that `shrinkRange()` gives today from Jun 27, 2017 (a962f1465a8). 24.2.7 is the oldest one tried.

## Rules of the project

LibreOffice wants bug reports, comments and commit messages written by a person, not by an AI. Code made with AI help needs permission first
and has to be named (as reported by Neowin, Nov 24, 2026). The 4 steps above can be tried by hand and told in your own words.

## Run it

`python3 sum.py` (needs libreoffice-calc and python3-uno)
`java -cp tla2tools.jar tlc2.TLC -deadlock -config today.cfg StaleSum.tla` (also fixed.cfg, knownbug.cfg)
