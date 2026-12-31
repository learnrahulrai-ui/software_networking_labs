# Worksheet: the warning that goes away

Work with `src/editor-document.c` and `src/editor-buffer-monitor.c`. No answers here.

## Phrases to hold on to

- "busy"
- "our own save"
- "forget what was seen"
- "a draft is a file too"

## Lines of attack

1. List every place that can turn the yellow bar off. For each, say what it knows about the file at that moment.
2. The watcher can be paused. What fault would come back if it was never paused?
3. Which files does the editor write in the first 10 seconds after you type? Which of them does the watcher watch?

## Table 1: the program stays open

| Step | File on disk | Text comes from | Text not in the draft | `pause_count` | `changed` | Yellow bar |
|---|---|---|---|---|---|---|
| Open | | | | | | |
| Type a word | | | | | | |
| 3 seconds | | | | | | |
| The other program writes | | | | | | |
| Type a word | | | | | | |
| 3 seconds | | | | | | |
| Save | | | | | | |

## Table 2: the computer goes down

| Step | Time of the file | Time of the draft | `modified_at` | `draft_modified_at` | What the screen says |
|---|---|---|---|---|---|
| Draft is written | | | | | |
| The other program writes | | | | | |
| Open again | | | | | |

## The hard step

In table 1, the other program writes in the same second in which the draft is written. Does the yellow bar ever show? Say which value would have to be asked again.

## Go through it a second time

- Do table 1 again without typing after the warning.
- Do table 1 again with a second change by the other program after the bar is gone.
- Write 1 sentence that must be true whenever the editor is not busy. Which of its variables would you compare?
