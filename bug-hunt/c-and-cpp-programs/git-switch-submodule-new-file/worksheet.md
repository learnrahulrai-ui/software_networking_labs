# Worksheet: the trial run that said "fine"

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "if (o->index_only || **!o->update**) return 0;" (unpack-trees.c, verify_absent_1)
   - In which situations is this right?
   - Who calls read-tree without `-u`, and still trusts the answer?
2. Phrase: "**state.force = 1**" (unpack-trees.c, check_updates)
   - Why may the writer use force? What has to be true?
   - What does force become for a submodule? Follow it to the command line that is started there.
3. Phrase: "`SUBMODULE_MOVE_HEAD_DRY_RUN`" (submodule.c)
   - Write down the full command line for the trial and for the write. Put them side by side. Which options differ?

## Value table

You are at v1. v2 has a new notes.txt and a changed code.c.

| | trial: is it looked at? | trial: answer | write: what happens |
|---|---|---|---|
| your new notes.txt | | | |
| your change in code.c | | | |
| your new other.txt | | | |

Which cell is the hard one? Why?

## Code

`git grep -n submodule_move_head`. For each caller: does a trial run come before it?
