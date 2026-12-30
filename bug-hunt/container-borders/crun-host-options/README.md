# Starting one container switches off memory protection for the whole machine

A container that shares the host's cgroup view makes crun mount cgroup2 again, without options.
The kernel keeps one set of options for the whole machine, so the new mount clears them for everybody.

- **Where:** crun, `src/libcrun/linux.c`, `do_mount_cgroup_v2()`. C code.
- **Other side:** kernel, `kernel/cgroup/cgroup.c`, `apply_cgroup_root_flags()`.
- **Read and run at:** crun 00f4f33 (December 26, 2026), systemd 255. Run on kernel 6.8 and on a freshly built mainline kernel 7.4.0 (f69035c81d7): the options are cleared on both. The kernel code (`apply_cgroup_root_flags`) is unchanged on mainline.
- **State:** reproduced on crun main.
- **Known?** The fault is known in others: runc fixed it in 1.6.1 (pull requests 5267 and 5641), youki has a fix posted on
  December 30, 2026, CRI-O has an open pull request (10454). No report found in crun on December 30, 2026.

## Two beliefs about one mount

| | crun | kernel |
|---|---|---|
| `mount("cgroup2", …)` for the container | sets up the container's own `/sys/fs/cgroup` | there is one cgroup2, a mount from the host's view sets its options |
| No options given | nothing special wanted | every option off |

## One run

| Step | What happens | `memory_recursiveprot` | Group with 300 MiB protected holds |
|---:|---|---|---:|
| 1 | systemd mounts cgroup2 at boot | on | |
| 2 | a slice gets `MemoryMin=300M`, a worker two levels down reads a 200 MiB file | on | 202 MiB |
| 3 | another program takes 2.1 GB on a 2.4 GB machine | on | 201 MiB |
| 4 | `crun run` with the host's cgroup view, runs one second, ends | **off** | |
| 5 | step 2 and 3 again | off | 202, then **97 MiB** |
| 6 | options put back by hand, step 2 and 3 again | on | protected again |

A container with its own cgroup view (Podman's default) changes nothing. That is the control run.

## Why a private cgroup namespace is safe

The kernel applies these flags only from the init cgroup namespace: `apply_cgroup_root_flags()` runs its body
`if (current->nsproxy->cgroup_ns == &init_cgroup_ns)`. A container with its own cgroup namespace is not in it, so its
cgroup2 mount cannot change the machine-wide flags. The bug is only the host-cgroup-namespace path, where the runtime
is still in the init namespace. This is also why LXC, which mounts cgroup2 inside the container's own cgroup namespace
by default (`src/lxc/cgroups/cgfsng.c`, `__cgroupfs_mount` via `fsopen`), does not hit it in its default setup.

## Who meets it

`podman run --cgroupns=host` as root, and privileged Kubernetes containers on CRI-O with crun. Podman passes no cgroup2
options (`pkg/specgen/generate/oci_linux.go`). The options stay off until somebody mounts again or the machine restarts.

## Checked, and not checked

- Checked: private and host view side by side, options read before and after, memory held under pressure three times.
- Not checked: CRI-O itself, a real Kubernetes node.

## The project's rule on AI help

crun accepts it if you understand and tested the change: [CONTRIBUTING.md](https://github.com/containers/crun/blob/main/CONTRIBUTING.md).
