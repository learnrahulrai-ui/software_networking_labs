# Random tester: freeze, stop, trace, move, kill

Status: a tool, no bug found with it yet.

`cgfuzz SEED ROUNDS` runs random operations on groups and small programs, then compares the kernel with a simple model.

- **Operations:** make and remove groups, freeze, move a process, SIGSTOP and SIGCONT, attach a debugger, interrupt it,
  let it go, SIGKILL, cgroup.kill.
- **The programs:** 3 threads each. They sleep, fork, vfork, start threads, exec, and sometimes end the main thread.
- **The model:** a thread must make progress, unless its process is stopped, held by the debugger or in a frozen group.
  Then it must not. `frozen` and `populated` in cgroup.events must match the model. A killed process must be gone in 8 s.

Why: other tools look for crashes. A thread that sleeps for good, or runs in a frozen group, is not a crash.

Things the model had to learn (all correct kernel behavior):

- A parent can wait for a child that stayed behind in a frozen group.
- exec by a second thread drops a debugger that was attached to the main thread only.
- exec sets signal handlers back, so a signal sent in that moment can kill.

Runs so far, on f69035c81d74 plus our trial fixes: 9 clean runs, about 8,000 operations.
