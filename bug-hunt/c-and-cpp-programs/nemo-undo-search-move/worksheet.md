# Worksheet: the way back

Work with `libnemo-private/nemo-file-undo-operations.c` and `nemo-file-operations.c`. No answers here.

## Phrases to hold on to

- "from where, to where"
- "the first file"
- "relative to"
- "the folder is gone"

## Lines of attack

1. What does a move write down for Undo? List every field. For each, find the place that reads it.
2. In which windows can a user select files that do not live in the same folder?
3. When 2 folders are merged, for which things is a pair noted: the folder, or the files in it?

## Table

| Step | Place of file 1 | Place of file 2 | `sources` | `destinations` | `src_dir` | `dest_dir` |
|---|---|---|---|---|---|---|
| 2 files in 2 folders | | | | | | |
| Found by a search, cut, paste | | | | | | |
| Undo | | | | | | |
| Redo | | | | | | |

Fill it a second time for a folder with 1 file that is merged into a folder of the same name.

## The hard step

After a merge, the old folder does not exist any more when Undo starts. Which value tells Undo that it was there, and who has to make it again?

## Go through it a second time

- Two files with the same name, from 2 different folders, are moved out of a search. Paste asks what to do. Take each answer in turn and do Undo.
- Do the table for "copy" instead of "move". Why is it right there?
- Write 1 sentence that must be true after Undo. Would a test with files from 1 folder ever make it false?
