# Worksheet: the memory killer's blind spot

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "**Ignore exiting tasks**" (cgroup_migrate_add_task)
   - Which thread of a process can exit while the process goes on?
   - What still points at that thread later?
   - Which files show it, and in which group?
2. Phrase: "if PROCS, skip over tasks which **aren't group leaders**"
   - Is the leader always in the same group as the other threads?
   - Who else walks with this flag? List them.
   - What does a caller do when the walk returns nothing?
3. Phrase: "Out of memory and **no killable processes**"
   - Was it true?
   - What does the page fault do next?

## Value table

Process 98: main thread 98, worker 99. Groups `old` and `new`, limit of `new` 60 MB.

| Step | thread 98 is in | thread 99 is in | `old/cgroup.procs` | `new/cgroup.procs` | memory in `new` |
|---|---|---|---|---|---|
| start in `old` | old | old | 98 | empty | 0 |
| 98 calls pthread_exit() | | | | | |
| `echo 98 > new/cgroup.procs` | | | | | |
| 99 asks for 100 MB | | | | | |

Which row is the hard one? Why?
