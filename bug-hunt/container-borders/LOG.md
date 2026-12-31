# Hunt log: borders between container projects (Dec 30, 2026)

The place of the bug and its fix must be C. Go projects appear as the other side only.
Trees: crun 00f4f33, conmon 91719a2, systemd 7f2c66b6, LXC 2cbdf01e3, util-linux cfbf76329, linux f69035c81d7,
Podman 61d45a5d1, containerd 7b1d672b9, moby 21e3f5ed3, runc 0dba42a, kubernetes 9480e9938fc.

## Found

| Page | Newer change | Older reader | Years between | State |
|---|---|---|---|---|
| [Container output goes missing](conmon-lost-output/README.md) | conmon 4ceae7092e55, Dec 3, 2026 | Podman attach reader, Nov 2017 | 9 | reproduced, no report found |
| [Starting a container switches off memory protection](crun-host-options/README.md) | systemd and kernel options read by everybody, 2020 on | crun `do_mount_cgroup_v2()` | 6 | reproduced. The same fault is known and fixed in runc, no report found for crun |

## Facts that two projects both keep

| Fact | Side 1 takes it to mean | Side 2 takes it to mean | Result |
|---|---|---|---|
| Attach socket is full | conmon: a watcher is slow, drop | Podman: every byte arrives | **found** |
| Options of the cgroup2 mount | crun: options of the container's own mount | kernel: one set for the whole machine | **found** |
| `memory.oom.group` | crun: set once at start in `scope/container` | systemd: writes 0 at the scope on daemon-reload | no harm: crun's value sits one level below, systemd never touches it |
| `memory.oom.group` with runc | runc tells systemd since June 2026 | systemd keeps it | already fixed |
| `io.weight` on daemon-reload | runc: writes the file only | systemd: writes its own 100 | open, not proven. Go side, so not ours |
| Huge pages in `memory.current` | systemd 259: counted | kubelet: a separate resource | known: kubernetes 144131 |
| Controllers switched on in a slice | kubelet: mine, they stay | systemd: off when no unit needs them, and since Dec 8, 2026 this really works | known: kubernetes 131567, fixed Dec 24 |
| Shim lists no processes | containerd: no task was ever started here | shim: the task ended, exit code waits to be read | open, not proven. Go on both sides, left on purpose (see below) |
| Task exit event | containerd sends it once | dockerd: reads events, does not look again after a lost connection | open, not proven. Go on both sides, left on purpose |
| Dead cgroup error code | kernel: ENODEV since Sep 2026, was ENOENT | conmon, crun, systemd: accept both on the paths read | no harm found |
| Scope with a zombie as its only process | systemd: refuses since Nov 6, 2026 | crun: passes a waiting, live process | no harm found |

**The Go lead in one paragraph.** On start, containerd's `shouldCleanupShim()` reads "the shim lists no processes" as "a task
was never created" and removes the shim. A task that ended while containerd was down lists no processes too, and its exit
code is still waiting there. After the removal the Kubernetes side reports exit code 255 for work that ended with 0, and
dockerd is never told. Read only, nothing was run.

## Ruled out, and why

- **systemd wipes crun's group-kill setting on daemon-reload:** crun writes its limits into `scope/container`. systemd writes only the scope.
- **conmon stops watching for memory kills:** already fixed on Oct 30, 2026 (17210cbe21f1).
- **conmon treats a dead cgroup as an error:** already accepts both codes since Nov 30, 2026.

- **A stuck file system in a container freezes systemd (PID 1):** reproduced on kernel 7.4.0 (f69035c81d7), but known. A
  container app holds an fd to a FUSE/NFS mount that never answers flush; on exit the task hangs past exit_signals() and
  pins a dying css; systemd's next cgroup realize calls cgroup_subtree_control_write -> cgroup_lock_and_drain_offline and
  waits there, so `systemctl` stops answering. c367ce5b31f (Sep 2026) made that wait interruptible and its own message
  says "the indefinite wait in the exit path remains a separate problem". So it is acknowledged upstream, and it is a
  single kernel bug, not a border between two projects. Left to the kernel thread.

- **conmon control-FIFO parsing (#733, #738, #739, Dec 2026):** read in full. A chain of self-contained fixes to conmon's
  own buffer, not a mismatch between two projects' beliefs about shared state. No border bug.
- **fuse-overlayfs diverging from kernel overlayfs semantics:** out of scope. fuse-overlayfs was rewritten in Rust in May
  2026 (528270c removed the C implementation), so any fix would not be in C.
- **pidfs field/ppid reporting changes (Oct-Dec 2026) vs a C runtime reading PIDFD_GET_INFO:** the kernel keeps old
  callers working by size; no C reader found that breaks. No harm.

- **systemd daemon-reload disturbs a crun container's delegated controllers or limits:** no. Tested on systemd 255: a
  crun `--systemd-cgroup` container pinned with cpuset plus memory and pids limits keeps all of them, and the scope's
  `cgroup.subtree_control` keeps every controller, across both `daemon-reload` and a scope property change. `Delegate=yes`
  gives the scope all controllers and systemd preserves enabled controllers in a delegated unit, so the Dec 2026
  controller-realize changes (428bfb93, e0a97859), which concern non-delegated slices, do not reach it.

- **conmon drops EXTEND_TIMEOUT_USEC from a container's sd_notify, so systemd kills a slow container:** intended, not a
  bug. In containers/conmon#461 (Nov 2023) giuseppe and alexlarsson judged that a rogue container could use
  EXTEND_TIMEOUT_USEC to prolong itself, and rhatdan decided to exclude it from the forward allowlist. A deliberate
  security boundary, so the drop is by design. (A real gap for an honest slow service, but the project chose it knowingly.)

## Projects' rules on AI help

- conmon: no sentence against it in its [AGENTS.md](https://github.com/containers/conmon/blob/main/AGENTS.md). A person signs off.
- crun: allowed if you understand and tested the change. No tool names in commits: [CONTRIBUTING.md](https://github.com/containers/crun/blob/main/CONTRIBUTING.md), [AGENTS.md](https://github.com/containers/crun/blob/main/AGENTS.md).
- systemd: allowed, but you must understand it and write to people yourself: [CONTRIBUTING.md](https://github.com/systemd/systemd/blob/main/docs/CONTRIBUTING.md).
- LXC: mostly AI-written code is not welcome: [CONTRIBUTING.md](https://github.com/lxc/lxc/blob/main/CONTRIBUTING.md).
- util-linux: allowed, `Assisted-by:` is welcome, no AI as author: [AGENTS.md](https://github.com/util-linux/util-linux/blob/master/AGENTS.md).
