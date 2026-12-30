# A removed group keeps counting as "frozen" in its parent

Status: **known, fix posted, not merged.** Shakeel Butt posted "cgroup/freezer: don't update the frozen state of removed
cgroups" on Nov 29, 2026. We found it on our own on Dec 30, then found that patch. It names the same cause.
Still broken in torvalds/linux f69035c81d74 (Dec 29, 2026): reproduced here. The old side of it is from 2019.

## What you see

Pause a group, kill it, remove it. From then on its parent gives a wrong answer in `cgroup.events`:

- **Parent with no children left:** `frozen 0` forever, even when everything in it is frozen.
- **Parent with one more child:** `frozen 1` while that child still runs.

Every group above the parent is wrong in the same way. Only removing those groups clears it.

## Two beliefs about one state

The state: a group that was removed while its last process is still exiting.

- **rmdir (2026):** "This group is gone. I took it out of the parent's numbers."
  `cgroup_destroy_locked()` in kernel/cgroup/cgroup.c. Since 93618edf7538, rmdir works as soon as `cgroup.procs` is
  empty. A process is hidden from that file before it has finished exiting.
- **Process exit (2019):** "My group lost its last process, so it is fully frozen now. I tell the parent."
  `do_cgroup_task_dead()` calls `cgroup_update_frozen()` (76f969e8948d). It does not ask if the group still exists.

Both are right alone. In 2019 a group could not be removed while a process was still in it.

## Steps

Parent P, child C. C holds one process with 300 MB.

| Step | P: live children | P: frozen children |
|---|---|---|
| 1. `echo 1 > P/C/cgroup.freeze` | 1 | 1 |
| 2. `echo 1 > P/C/cgroup.kill`. The process wakes up to die, so C is not frozen now | 1 | 0 |
| 3. The process is hidden from `cgroup.procs`. It is still freeing its memory | 1 | 0 |
| 4. `rmdir P/C` works. C is not frozen, so only the first number changes | 0 | 0 |
| 5. The process is done. C has 0 processes and 0 frozen ones, so C "is frozen" | 0 | **1** |

P is frozen when both numbers are equal. They are now 0 and 1, and nothing ever sets them right.
Add one running child D: live children 1, frozen children 1. P says "frozen" while D runs.

## Who meets it

- A tool that deletes a paused container by "kill, then retry rmdir until it works". crun's code does this
  (`destroy_cgroup_path()`). Read in the source, not run with crun itself.
- Anything that removes a child group while the parent is paused. The child then has the freeze order too.
- What breaks later: a pause of the outer group. runc's `waitFrozen()` waits 10 seconds for `frozen 1` and then fails.
  Example: a container that runs containers inside. One bad delete inside, and the outer pause fails from then on.
- What is silently wrong: a tool that copies a paused group's files or memory once it reads `frozen 1`.

With a small C program that retries rmdir: 78 of 80 tries went wrong. With `rmdir` only after `populated 0`: 0 of 40.

## Run it

`tools/` has the test machine: `mk.sh` builds the disk, `run.sh TEST bzImage` starts it.

- `never-frozen.sh`: the parent stays at `frozen 0`. The control run waits for `populated 0` before rmdir and is fine.
- `frozen-too-early.sh`: the parent says `frozen 1` while a task in the other child is stuck in a write (state D).
  Needs an ext4 disk as /dev/vda.
- `how-often.sh`: 20 fresh parents for each process size.

| | today's kernel | with trial-fix.diff |
|---|---|---|
| Parent after removal, nothing running | frozen 0 (wrong) | frozen 1 |
| Parent while the other child's task is stuck | frozen 1 (wrong) | frozen 0 |
| Bad parents, `how-often.sh` | 78 of 80 | 0 of 80 |

## Model

`RemoveFrozen.tla`, checked with TLC.

- `knownbug.cfg`: finds the older bug fixed by 4e381a1ef59. This shows the model can find a real one.
- `today.cfg`: finds this bug in 6 states.
- `fixed.cfg`: 28 states, no error.

## Checked and not checked

- Checked: the control run, a fixed kernel, two CPU counts, process sizes from 0 to 200 MB.
- Checked: 4e381a1ef59 (Dec 2026) changed this code and is in the tested kernel. It does not cover this.
- Not checked: real container tools, kernels between v7.1 and today, the linux-next tree.
- The posted patch was read in the public linux-mm mirror on GitHub (pull 6499). The mailing list was out of reach.
- trial-fix.diff only proves the cause. The posted patch is the real one. It also fixes the parent's missing re-check,
  as the trial fix does.
