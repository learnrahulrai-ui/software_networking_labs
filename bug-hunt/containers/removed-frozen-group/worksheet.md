# Worksheet: the removed frozen group

Fill in the blanks. Answers are not in this file.

1. Which file of a group tells you if it is frozen? ______
2. A parent P is frozen when two numbers are equal. Name both: ______ and ______
3. A process is exiting. Which is empty first, `cgroup.procs` or the group itself? ______
4. Fill in the table for parent P with one child C.

| Step | live children | frozen children |
|---|---|---|
| C is frozen | | |
| C is killed, its process is still exiting | | |
| `rmdir C` works | | |
| The process is done | | |

5. P has a second child D that is running. After the last row above, what does P say? What is true?
6. Why was the code at process exit right in 2019?
7. Where would you put the check "does this group still exist"? What else has to be looked at again after rmdir?
8. Change `RemoveFrozen.tla` so that rmdir waits until the process is gone. Does TLC still find the problem?
