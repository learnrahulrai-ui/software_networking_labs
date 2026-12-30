# Worksheet: the stash that nobody holds

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "Mark objects recorded in **rebase state files** as reachable" (reachable.c)
   - Who calls this function? List every caller.
   - Which other program decides what is in use? Does it call it?
   - Which other command writes an object number into a file of its own?
2. Phrase: "Geometric repacking uses cruft packs, so **we don't have to prune separately**" (odb/source-files.c)
   - What did the separate prune do that the repack does not?
   - Since when is this path the default?
3. Phrase: "**--all --reflog --indexed-objects**" (repack.c)
   - Write down what each of the three covers.
   - Name a place in `.git` that none of the three covers.

## Value table

Limit = 14 days. The stash commit S is made on day 0.

| Step | S is in a branch? | S in rebase-merge/autostash? | age of S | S is stored in | `git cat-file -e S` |
|---|---|---|---|---|---|
| day 0, rebase stops | | | | | |
| day 1, clean-up | | | | | |
| day 15, clean-up | | | | | |
| day 15, `rebase --continue` | | | | | |

Which row is the hard one? Why?

## Code

`git grep -n add_rebase_files` and `git grep -n "indexed-objects"`. How many places do you have to change?
