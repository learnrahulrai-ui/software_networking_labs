# Worksheet: "not updated"

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "**Do the real check now** because we have had correct CE_NEW_SKIP_WORKTREE" (unpack-trees.c)
   - Why was the check not real before?
   - For which paths can `verify_absent()` say no at this point? Look at its first line.
   - Who reads the answer?
2. Phrase: "Inability to sparsify or de-sparsify individual paths **is not an error, but just a warning**"
   - The loop above has two calls that can fail. For which of the two is the sentence true?
   - What does each of them protect?
3. Phrase in the message: "already present and **thus not updated**"
   - Which function writes files? Does it know about the warning?

## Value table

A: src/notes.txt, new on main, inside the sparse area. B: big/notes.txt, new on main, outside it. You have both files.

| Step | A: CE_ADDED | A: NEW_SKIP | A: answer | B: CE_ADDED | B: NEW_SKIP | B: answer |
|---|---|---|---|---|---|---|
| after merged_entry() | | | | | | |
| after mark_new_skip_worktree() | | | | | | |
| after loop 2 | | | | | | |
| after check_updates(), the files hold | | | | | | |

Which row is the hard one? Why?

## Code

`git log -L :verify_absent:unpack-trees.c` and `git show 681c637b4a`. Read the three points in that commit message. Which
of them holds for a file that Git does not track?
