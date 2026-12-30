# Worksheet: the removed frozen group

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "Return 0 on success, -EBUSY if a **userspace-visible** task or an online child remains."
   - Which tasks are not visible? Name the moment a task becomes invisible.
   - What can an invisible task still change in its group?
   - Compare with 2019: could rmdir work with any task inside?
2. Phrase: "**all of its own tasks are frozen**"
   - What is the answer for a group with 0 tasks?
   - Who asks this question, and when is it asked last?
   - Does the one who asks know if the group still exists?
3. Phrase: "If the dying cgroup is frozen, **decrease** frozen descendants counters"
   - What if the group is not frozen now, but will be later?
   - Which two numbers must be equal? Who writes each one?

## Value table

Parent P, child C with one process, child D that runs. Fill in every row.

| Step | live children | frozen children | what P says | what is true |
|---|---|---|---|---|
| C is frozen, D runs | 2 | 1 | | |
| C is killed, still exiting | | | | |
| `rmdir C` works | | | | |
| the process is done | | | | |
| D freezes | | | | |

Which row is the hard one? Why?
