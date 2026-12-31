# Worksheet: the question that comes too late

Work with `src/document.c` of Geany (newest) and with commit abbe1c984. No answers here.

## Phrases to hold on to

- "ask, then write"
- "a quiet moment"
- "the file in front"
- "make sure the user is not prompted again"

## Lines of attack

1. List every caller of `document_check_disk_status()`. For each, say what it does in the line after the call, and what it needs to be true there.
2. Which of the callers has a problem with a mouse click, and which has none?
3. The function that runs later first compares the file with the one in front. Which files can fail that test? What is left of the question then?

## Table 1: 1 file, a program writes it while Geany is in front

| Step | On disk | `priv->mtime` | Function waiting for the quiet moment | `priv->protected` | Bar on the screen |
|---|---|---|---|---|---|
| Open | | | | | |
| Type a word | | | | | |
| The other program writes | | | | | |
| Ctrl+S: the check returns | | | | | |
| Ctrl+S: the text is written | | | | | |
| The quiet moment | | | | | |

## Table 2: 2 files with unsaved text, the one behind is changed, Save All

| Step | On disk | `priv->mtime` | Function waiting | `priv->protected` | File in front |
|---|---|---|---|---|---|
| The other program writes | | | | | |
| Save All: the check returns | | | | | |
| Save All: the text is written | | | | | |
| The quiet moment | | | | | |

## The hard step

The key Ctrl+S itself also starts a check, before Save starts its own, when the last check is more than 30 seconds old. Fill table 1 for that case.
A repair that looks only at the second check: does it help?

## Go through it a second time

- Do table 2 again with the version before the commit.
- Do table 1 again with a file that the other program deletes instead of changing.
- Write 1 sentence that must be true at the moment when Save starts to write. Which variables does it need?
