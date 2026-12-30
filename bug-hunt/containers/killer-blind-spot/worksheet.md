# Worksheet: the memory killer's blind spot

Fill in the blanks. Answers are not in this file.

1. Write a C program whose main thread ends while a worker goes on. Which call ends only the main thread? ______
2. Start it in group `old`, move it to `new`, and write down what each file shows.

| File | shows |
|---|---|
| `old/cgroup.procs` | |
| `new/cgroup.procs` | |
| `new/cgroup.threads` | |

3. Which code decides which threads move? Which threads does it skip? ______
4. Which flag makes a walk visit main threads only? ______
5. `new` is full. How many processes does the killer find there? What happens to the page fault? ______
6. `old` is full. Whom can the killer pick, and why is that wrong? ______
7. A walk over all threads would visit a process with 100 threads 100 times. Write one rule that visits it once,
   in the right group.
8. In `KillerScan.tla`, what does `Seen` have to equal? Which of the two sides did you change in question 7?
