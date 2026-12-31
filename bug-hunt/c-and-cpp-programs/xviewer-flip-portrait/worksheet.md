# Worksheet: a mirror and a quarter turn

Work with `src/xviewer-image.c`, `xviewer-image-jpeg.c` and `xviewer-transform.c`. No answers here.

## Phrases to hold on to

- "first this, then that"
- "a mark in the photo"
- "2 turns can change places"
- "right on the screen"

## Lines of attack

1. Take a sheet of paper, write "F" on it. Mirror it, then turn it a quarter. Now do it the other way round. When are the results the same?
2. `xviewer_transform_compose (a, b)`: which of the two happens first? Find the answer in what `cairo_matrix_multiply` promises.
3. Find all callers of `xviewer_transform_compose`. For each, write down in words what is done first on the screen.

## Table: photo with mark 6, then Flip Horizontal, then Save

| Step | Pixels in the file | Mark in the file | `trans_autorotate` | `trans` | The composition | The screen |
|---|---|---|---|---|---|---|
| Open | | | | | | |
| Flip Horizontal | | | | | | |
| Save | | | | | | |
| Open again | | | | | | |

Fill it again with Rotate instead of Flip, and again with mark 1.

## The hard step

For which of the 8 marks and which of the 4 clicks does the order matter? Make the table of 32 fields before you look at the model.

## Go through it a second time

- 2 clicks: Rotate, then Flip Horizontal, mark 6.
- Save twice without closing. What are `trans` and `trans_autorotate` after the first save?
- Write 1 sentence that must be true after every save. Which 2 pictures do you compare?
