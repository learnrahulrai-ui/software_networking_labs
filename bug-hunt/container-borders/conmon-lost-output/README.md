# Container output goes missing, and the command still says success

`podman run` and `podman exec` can lose parts of a container's output when the reading side is a little slow.
The exit code stays 0.

- **Where:** conmon, `src/conn_sock.c`, `write_back_to_remote_consoles()`. C code.
- **Newer change:** [4ceae7092e55](https://github.com/containers/conmon/commit/4ceae7092e55445c37663e6e69cb544999588b7b), December 3, 2026.
- **Older reader:** Podman, `libpod/oci_conmon_attach_common.go`, `redirectResponseToOutputStreams()`. Reads this socket since the first Podman code, November 2017: 9 years.
- **Read at:** conmon 91719a2 (December 16, 2026), Podman 61d45a5d1 (December 26, 2026).
- **State:** reproduced. In conmon's main branch only. The newest release tag, v2.2.1, does not have it.
- **Known?** Not found in conmon's issues and pull requests on December 30, 2026.

## Two beliefs about one full socket

conmon reads the container's output and passes it to Podman over a socket. The socket has a fixed size.

| | conmon since December 3 | Podman |
|---|---|---|
| What the reader is | somebody watching | the user's command, `> dump.sql` or `\| gzip` |
| Socket is full | "Drop this message instead of stalling the main loop; the log file still has it" | cannot see it |
| A piece is missing | fine, read the log | cannot see it, reports the exit code of the container |

The sentence about the log is not true for `podman exec`: Podman always starts it with no log
(`oci_conmon_exec_common.go:394`, `define.NoLogging`). It is also not true for `podman run --log-driver none`.

The change had a good reason. Before it, one client that never read could stop conmon for good.

## One run

`podman exec db pg_dump app | gzip -9 > backup.gz`. Sizes from the test below.

| Step | Who | What happens | Container pipe | Socket | Lost so far |
|---:|---|---|---:|---:|---:|
| 1 | container | writes as fast as it can | 64 KiB, full | 0 | 0 |
| 2 | conmon | reads 8 KiB, sends 8 KiB, again and again | 64 KiB | grows | 0 |
| 3 | gzip | takes less per second than conmon sends | 64 KiB | full | 0 |
| 4 | conmon | reads the next 8 KiB from the pipe, send says EAGAIN | 56 KiB | full | 0 |
| 5 | conmon | goes on to the next read | 48 KiB | full | **8 KiB** |
| 6 | container | the pipe has room, so it never slows down | 64 KiB | full | 8 KiB |
| 7 | all | steps 4 to 6 repeat | | | 9.2 MB |
| 8 | Podman | sees the end, exit code 0 | 0 | 0 | 9.2 MB |

## What was measured

The container writes 14,888,896 bytes. Same machine, same Podman, only conmon differs.

| Command | conmon before the change | conmon main | Exit code |
|---|---:|---:|---:|
| `podman run … > file` | 14,888,896 | 14,573,504 | 0 |
| `podman run … \| gzip -9` | 14,888,896 | 9,089,024 | 0 |
| `podman exec … \| gzip -9` | 14,888,896 | 5,648,384 | 0 |

The numbers after the change differ from run to run. A plain file on a fast disk loses data too.

## Who meets it

Anyone who takes data out of a container through a pipe, a file or ssh: database dumps, `tar` copies, build output.
More than about 200 KB of output and a reader slower than the container is enough.

## The model

`AttachOutput.tla`. Two promises: no hole in what arrives, and conmon always notices that the container ended.

| What conmon does when the socket is full | Reader is slow | Reader is gone |
|---|---|---|
| waits (before) | both hold | conmon never notices the end |
| drops (now) | **a hole** | both hold |
| stops reading the container, keeps its loop running | both hold | both hold |

Run one: `java -cp tla2tools.jar tlc2.TLC -config drop-TRUE.cfg AttachOutput.tla`. All six take about 10 seconds.

## Checked, and not checked

- Checked: old and new conmon side by side, `run` and `exec`, with and without a log, output compared line by line.
- Checked: a trial change of the third kind ([trial-fix.patch](trial-fix.patch)) passed all three commands with full output. It is not finished: a client
  that never reads makes conmon slow to leave.
- Not checked: `podman attach`, CRI-O, a terminal (`-t`), Podman's own newest build (4.9.3 was run, the newest source read).
- Not read: the review comments on the pull request that made the change. The site limited the reading.

## The project's rule on AI help

conmon's [AGENTS.md](https://github.com/containers/conmon/blob/main/AGENTS.md) has no sentence that forbids it. It asks for a sign-off by a person and a bats test.
