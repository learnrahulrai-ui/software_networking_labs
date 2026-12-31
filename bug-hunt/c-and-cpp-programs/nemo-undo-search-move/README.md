# Nemo and Caja: Undo after a move puts the files into the wrong folder

**Programs:** Nemo, the file manager of Linux Mint, and Caja, the file manager of MATE. Both in C.
**Seen in:** Nemo 6.4.5 and Caja 1.26.4 of Ubuntu 26.04, and the newest Nemo (6.8.7, 4aea587, Dec 14, 2026), built here.
**Harm:** all files of a move land in 1 folder, or outside their folders, and nothing says so. Which file belonged where is lost.
**Known in the parent program:** Nautilus issue 828, "Undo After Move from Search Returns All Files To First File's Directory". Nemo and Caja were
made from Nautilus and still have it. In their own trackers I found no report.

![Search, paste into album, Undo: all 3 files are now in 2024 Goa](search-undo.png)

## Steps, all ordinary, default settings

**A. Files found by a search**

1. In the folder `pictures` there are `2024 Goa/beach-1`, `2025 Shimla/snow-1` and `family/grandma-1`.
2. Press Ctrl+F, search for `1.txt`. All 3 show up. Ctrl+A, Ctrl+X.
3. Go to the folder `album`, Ctrl+V. All 3 are there. So far all is right.
4. Ctrl+Z, because that was a mistake.
5. All 3 files are now in `2024 Goa`. `2025 Shimla` and `family` are empty.

With 500 photos from 40 folders, all 500 land in 1 folder.

**B. A folder with the same name**

1. Move the folder `pictures` into `album`, which already has a folder `pictures/2024 Goa`. Press **Merge** (2 times).
2. Ctrl+Z.
3. The folder `pictures` does not come back. `beach-1` lies loose beside `album`, `family` and `2025 Shimla` too.

![Merge, then Undo: the folder pictures is gone, beach-1 lies loose](merge-undo.png)

**Redo** after that is wrong too: in A it moves only 1 of the 3 files again, in B none.

## The two beliefs

| Who | What it believes |
|---|---|
| The move, `nemo_file_undo_info_ext_add_origin_target_pair()` | Files can come from different folders, so it notes a pair for every file: from where, to where |
| Undo, `ext_move_undo_func()` in `nemo-file-undo-operations.c` | All files came from 1 folder, the folder of the first file. It moves everything to `src_dir` and never looks at the pairs. The comment in the code says "Relative to src_dir" |

Each is right for a move out of 1 folder. Search results and Merge break it. In Caja it is `caja_undostack_manager_undo()`, `action->src_dir`.

### Every value in case A

| Step | beach-1 | grandma-1 | snow-1 | Pairs noted | `src_dir` |
|---|---|---|---|---|---|
| Start | 2024 Goa | family | 2025 Shimla | | |
| Cut and paste | album | album | album | all 3, right | 2024 Goa |
| Undo | 2024 Goa | **2024 Goa** | **2024 Goa** | not used | 2024 Goa |

## Who meets it

- Everybody who moves files out of a search, or moves a folder onto one with the same name, and then presses Undo.
- Nemo is what every user of Linux Mint Cinnamon has. How many of them do these steps: not measured.
- Undo after a move out of 1 folder, without Merge, is right.

## Checked

- With real keys: A and B in Nemo 6.4.5, in the newest Nemo and in Caja 1.26.4. All wrong, every time.
- `trial-fix.diff` on the newest Nemo: A and B right, Undo and Redo.
- Thunar 4.20.7, case B with the same steps: right. It keeps a pair for every file and uses it.
- The model: `today.cfg` puts a file into the wrong folder in 2 steps, `today-one-folder.cfg` shows why it looks right in daily use,
  `fixed.cfg` holds (846 states).

## Not checked

- Linux Mint itself. Ubuntu's package and the newest source were used.
- The fix does not give a file its old name back when the move had renamed it. That is a different, reported fault (Nemo 3157).
- The fix makes 1 step per folder. With many files in mixed order that means many small moves. A real patch would want to sort them first.
- The newest Caja was read (same lines), not built.
- **Earlier reports:** 14 searches in Nemo's tracker, 3 in Caja's (both on GitHub) and 2 web searches. Only Nautilus 828 is the same. GNOME's tracker and the
  forum of Linux Mint can't be opened or searched from here, so I don't know what the Nautilus people decided. Read 828 first.
- Nemo pull request 3921 (open, December 2026) works on the same file, on undo after a move that failed.

## Rules of the project

Nemo and Caja have no contributing file and no rule on AI in their repositories. A report should name Nautilus 828.

## Files

- `scripts/try.sh search nemo`, `merge nemo`, also with `caja`: cases A and B in the real program, with lists and pictures.
- `UndoMove.tla` and 3 `.cfg` files: the model.
- `trial-fix.diff`: only to show that the cause is right.
- `worksheet.md`: the questions without the answers.
