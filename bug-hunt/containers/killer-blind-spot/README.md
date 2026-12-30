# The memory killer looks for a process where its main thread died

Status: **known, fix posted, not merged.** Zhan Xusheng posted "mm: memcontrol: don't miss processes whose leader has
exited in OOM scans" on Oct 26, 2026. We found it on our own on Dec 30, then found that patch. It names the same cause.
Still broken in torvalds/linux f69035c81d74 (Dec 29, 2026): reproduced here.
The scan is from July 2019. The same blind spot in `cgroup.kill` was fixed in October 2026 (da13e0e72a73).

## What you see

A program ends its main thread with `pthread_exit()` and goes on in worker threads. Then it is moved to another group.

- **The new group runs out of memory:** nobody is killed. The program hangs in a page fault and uses a whole CPU.
  Seen: 4122 out-of-memory events in 6 seconds, 0 kills.
- **The old group runs out of memory:** the program is killed there, though it left that group and has no memory in it.

## Two beliefs about one state

The state: a process whose main thread has exited while other threads run.

- **Moving (cgroup_migrate_add_task):** "An exited thread does nothing. I leave it behind and move the live ones."
- **Memory killer (mem_cgroup_scan_tasks):** "Each process is found through its main thread, in the group where that
  thread is." It walks with `CSS_TASK_ITER_PROCS`, so it only sees main threads (f168a9a54ec3, 2019).

## Steps

Groups `old` and `new`. `new/memory.max` is 60M. Swap is off.

1. Process 98 starts in `old`. Thread 98 is the main thread, thread 99 is a worker.
2. Thread 98 calls `pthread_exit()`. The process lives on in thread 99.
3. `echo 98 > new/cgroup.procs`. Thread 99 moves. Thread 98 has exited, so it stays in `old`.
4. `old/cgroup.procs` still shows 98. `new/cgroup.procs` is empty. `new/cgroup.threads` shows 99.
5. Thread 99 asks for 100 MB. `new` is full at 60 MB.
6. The memory killer walks `new` for main threads and finds none: "Out of memory and no killable processes".
7. The page fault is tried again, and step 6 repeats for as long as we watched.

## Who meets it

Two things have to come together, so this is not an everyday bug:

- A program whose main thread quits early. Allowed and documented, but most programs don't do it.
- A move after that: a service manager, a login tool or an admin writes its PID into another group.

A container that is started in its group and never moved does not meet it.

## Run it

- `new-group.sh`: the hang. The control program keeps its main thread and is killed as it should be.
- `old-group.sh`: the wrong kill.
- `same-parent.sh`: what is **not** broken. The limit is on the parent, and `old` was removed. The killer still finds
  the process, because the exited thread keeps the removed group in the walk.

| | today's kernel | with trial-fix.diff |
|---|---|---|
| `new` is full | 0 kills, 100% CPU | killed at once |
| `old` is full because of another process | moved process killed, then the real cause | only the real cause killed |

## Model

`KillerScan.tla`, checked with TLC.

- `knownbug.cfg`: finds the older bug fixed by ff056011e9f. This shows the model can find a real one.
- `today.cfg`: finds this bug in 3 states.
- `fixed.cfg`: 18 states, no error.

## Same belief in other places (read, not run)

- `mem_cgroup_get_oom_group()` gets the exited main thread. So `memory.oom.group` of the old group is used.
- `cpuset_attach()` and `lru_gen_attach()` only look at main threads that are part of the move.

## Not checked

- Older kernels and the linux-next tree. The posted patch was read in the public linux-mm mirror on GitHub (pull 5637).
- trial-fix.diff only proves the cause. The posted patch is the real one.
