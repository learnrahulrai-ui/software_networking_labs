# Worksheet: old disks after a move

No answers here. Read `compare_super1()` in `super1.c` and `Incremental()` in `Incremental.c` of mdadm first, twice.

## The set-up

- A mirror on two small disks. Two bigger disks take over, one after the other. Then the array grows.
- The old disks are removed from the array, but not from the computer.
- The computer restarts. Disks show up one by one, in any order.

## Phrases to stop at

| Phrase | Where | Ask |
|---|---|---|
| "wrong other info" | `super1.c` | which of these facts can change in the life of an array? |
| "metadata mismatch between ... and chosen array" | `Incremental.c` | who was chosen, and why that one? |
| `events` | `super1.c`, `Incremental.c` | at which line is it looked at for the first time? |
| "not enough to start safely" | `Incremental.c` | what happens after that line, and when? |
| `--run` | `mdadm-last-resort@.service` | what does it know about the other disks? |

## Lines of attack to try

1. List every command that changes size, level, number of disks or chunk size. On which disks does it write?
2. Which disk does it not reach any more?
3. Put the checks at start in order. Which one comes first?
4. Do the same steps without the grow. What differs?
5. Try each order in which four disks can show up.

## Fill in, one row per step

| Step | Old disk: size, count, files | New disk: size, count, files | Chosen disk | What the user sees |
|---|---|---|---|---|
| start | | | | |
| both disks swapped | | | | |
| grown | | | | |
| more files saved | | | | |
| restart, old disk first | | | | |
| new disk shows up | | | | |
| 30 seconds later | | | | |

## Then answer

- Which two questions are asked, and in which order would you ask them?
- What does the user do next, and does it make things worse?
- Which other arrays than a mirror are hit, and how does it look there?
