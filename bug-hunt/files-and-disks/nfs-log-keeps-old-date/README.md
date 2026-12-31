# NFS: a log that one computer is writing keeps last week's date for all the others, and a clean-up deletes it

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026) and with **Ubuntu's own kernel 7.0.0-56**. Ubuntu 6.8 and 6.17: right every time.
A trial fix gives 0 wrong.

**Harm:** a program on computer A adds lines to a log on your NFS server, all day. On the server, and on every other client, the log keeps the date
it had when the program opened it. Only A sees the right date.

| Everyday program on the server or on computer B | What it does |
|---|---|
| `find /export -name '*.log' -mtime +7 -delete` | **deletes the log while it is being written** |
| nightly `tar` with a list (`-g`) | "not changed", **leaves it out of the backup** |
| `ls -l`, a check "is the job still writing?" | last week |

Nobody gets an error, the program that writes doesn't either.

**Class:** two owners (2 of 5). A file's date has two owners: the client that holds the file, and the server. Each one points to the other.

**Setup:** Linux server 6.18 or newer, Linux client 6.16 or newer, both with defaults (NFS 4.2). Files that are opened **for writing only**: `>>`, `>`, logs, job output.

**Earlier reports: half of this is known, and a repair is on its way.** Corrected on Dec 31, 09:05 UTC; the first version of this page said "none found".

| Part | Known? |
|---|---|
| another client (B) sees the old date after the data was written | **Yes.** Oct 29, 2026, pull request 6 of `pynfs`, the test suite of the NFS developers: test DELEG27 fails for exactly this reason, "server gap or test assumption is open". A repair was posted on Dec 16 to 18, 2026 ("count a timestamp delegation the holder wrote through as modified", in "nfsd: a pile of bugfixes"). Not in this tree, not tried here |
| programs on the server itself see the old date | The same series brings a test "as a local process sees them". I could not read its text, so I don't know what it calls right |
| what it does to people: clean-ups delete a log in use, tar leaves it out | not found in 17 searches and about 25 pages |
| `cp -p`, `mv`, `tar x` lose a file's old date | Yes, reported in July 2026, repairs posted in September and December. See the end |

So don't report this page as a new bug. What it adds is the harm. lore.kernel.org and one mail on lkml.org refused access, bugzilla.proxmox.com (bug 7621) wanted a browser check.

## The two beliefs

A server can lend a file to a client ("delegation"). Since 2025 it can lend the file's **dates**, too. Then two repairs came, each right alone:

| Code in `fs/nfsd/nfs4state.c` | believes |
|---|---|
| `nfs4_open_delegation()`, commit e5e9b24ab8fa, July 2025, in 6.18 | "The client answers for the dates now. So I stop the file system from changing them (`FMODE_NOCMTIME`). Whoever asks gets the date from the client" |
| `nfsd4_deleg_getattr_conflict()`, commit 304d81a2fbf, April 2026, in 7.1. Computer B asks | "I ask the client that holds the file. Its data is already here, same size, so the file is **not modified** there. I answer from my own disk" |

The second one throws the client's answer away, the right date included. And on its own disk the date was stopped by the first one.

Programs on the server itself don't even ask: `stat()` goes to ext4 or XFS, not through the NFS server.

What the server got from the client, and what it told B (I added one line of output to the kernel):

    from A: modified 0, size 930, date: now
    to B:              size 930, date: 8 days ago

## Every value, step by step

The log was last written 8 days ago. The program runs once a week and adds to it.

| Step | What happens | size on the server | date on the server | date that the client keeps |
|---|---|---|---|---|
| 1 | the server has the log | 1890 | 8 days ago | |
| 2 | client: `job >> weekly.log`. The server lends the file, with its dates | 1890 | 8 days ago | 8 days ago |
| 3 | client writes a line, it arrives on the server | **1904** | **8 days ago** | now |
| 4 | 499 more lines | 9782 | 8 days ago | now |
| 5 | server: `find -mtime +7`: 8 > 7, delete | gone | | now |
| 6 | client writes on, to a file without a name | | | |

    a right date at step 5: 0 days. 0 > 7 is false, the log stays

**The hard step is 3.** The write goes into the same file system as always, the size grows. One flag on the open file says "leave the date alone".

If somebody else **opens** the file, the server calls it back from the client and the date is right from then on. `find`, `ls` and `tar -g` look at the date and don't open it.

## Result

`old_log.py`, a log that the client adds to 5 times a second:

| Server and client | `ls -l` shows last week | tar with a list leaves it out | `find -mtime +7 -delete` deletes it |
|---|---|---|---|
| newest, NFS 4.2 (default) | **5 of 5** | **5 of 5** | **5 of 5** |
| newest, NFS 4.1 (never lends the dates) | 0 of 5 | 0 of 5 | 0 of 5 |
| newest, trial fix | 0 of 5 | 0 of 5 | 0 of 5 |

`two_clients.py`, A writes a line a second, B is another client:

| | A sees last week | B sees last week | server sees last week | clean-up on B deletes the log in use |
|---|---|---|---|---|
| newest, NFS 4.2 (default) | 0 of 5 | **5 of 5** | **5 of 5** | **5 of 5** |
| newest, NFS 4.1 | 0 of 5 | 0 of 5 | 0 of 5 | 0 of 5 |
| newest, trial fix | 0 of 5 | 0 of 5 | 0 of 5 | 0 of 5 |

One virtual machine that is server and client, `ubuntu_vm.sh`:

| Ubuntu kernel | date on the server while the client writes | deleted by the clean-up |
|---|---|---|
| 6.8.0-163 | now | 0 of 3 |
| 6.17.0-42 | now | 0 of 3 |
| 7.0.0-56 | **the old one** | **3 of 3** |

For which files, newest kernel (`why.sh`): opened for writing only: the date stands still. Opened for reading and writing (databases, virtual machine disks):
the date moves. The flag sits on one open file inside the server, and those writes go through another one. That is by reading, not traced.

## The same cause, a sign of life

A touches a file every 2 seconds to say "I am alive". B calls A dead when the file is older than 15 seconds. `alive.py`, A lives the whole time:

| A's sign of life | NFS 4.2 (default): B calls A dead | NFS 4.1 | trial fix |
|---|---|---|---|
| `touch alive` | **5 of 5**, after 15 s | 0 of 3 | 0 of 5 |
| `echo alive >> alive` | **5 of 5**, after 15 s | 0 of 3 | 0 of 5 |
| `date > alive` | 0 of 5 | 0 of 3 | 0 of 5 |
| `rm alive; touch alive` | 0 of 5 | 0 of 3 | 0 of 5 |

After 150 s of touching the date that B sees is 152 s old. It never catches up while A holds the file.

| Step | What happens | date on the server | date that A keeps | what B is told |
|---|---|---|---|---|
| 1 | A: `touch alive`. The server lends A the file with its date | 0 s old | 0 s old | |
| 2 | 2 s later A: `touch alive`. A holds the date, so it sends **nothing** | 2 s old | 0 s old | |
| 3 | 16 s: B asks for the date. The server asks A: "did the data change?" "No" | **16 s old** | 0 s old | **16 s old** |

    16 > 15, B takes over, and now two computers do the job

Two Ubuntu machines (A on the server itself, B over the network), a touch every 2 seconds, one run of a minute each:

| Ubuntu kernel | B sees: `touch` | `echo >>` | `date >` |
|---|---|---|---|
| 7.0.0-56, NFS 4.2 | **59 s old** | **59 s old** | 1 s |
| 6.17.0-42, NFS 4.2 | **60 s old** | 1 s | 1 s |
| 7.0.0-56, NFS 4.1 | server: 0 s | server: 0 s | server: 0 s |

So the `touch` part is older than the log part: Ubuntu 6.17 has it, too. By its description the repair of December counts written **data**. A touch writes none. I did not try the repair.

**Who is safe:** a program that **opens** the file before it looks at the date. The open calls the file back from A, and the date is right.
Debian's own lock program (`lockfile-create`, `lockfile-touch`) does that. A held 3 locks for 7 minutes and touched them once a minute,
B asked every 20 seconds: refused every time, on NFS 4.2 and 4.1, and on two Ubuntu machines (6.17, 7.0).
When B asked for the first time after 5 and a half minutes, the lock's date on the server was that old, too, and more than 5 minutes make a lock invalid:
still refused, 3 of 3, because the program opens the lock file and then looks again.

**Who is fooled:** scripts with `stat`, `find -mmin +5`, `ls -l`, and monitors that look at a file's age.

    until it is fixed:  date > alive      instead of   touch alive

## Against this find

- Databases and disks of virtual machines are not hit, see above.
- `rsync`, `borg` and `restic` also compare the size. A log that grows is noticed.
- When the program closes the file, the client gives the date back later, and the server is right again: after 60 s with the server's normal settings (measured once).
- While A has lines that are not on the server yet, B gets the right date. A normal client sends them within 30 seconds, then B sees the old date again.
- Computer B I tested only on the newest kernel. On Ubuntu 7.0 I tested only programs on the server.
- A clean-up normally deletes logs that nobody writes. It needs a program that opens an old log, or keeps one open for longer than the clean-up's limit.
- Stopping the date was a choice: without it the date could jump back when the client returns the file. The patch does not say what others see meanwhile.

## Who meets it

    needs all of these:
      an NFS server with a kernel from 6.18 on, clients from 6.16 on
      a program on a client that writes to a file for a long time, write-only
      a program on the server or on another client that goes by dates
    then: every time

Weekly jobs that add to one log, long computations with their output in one file (`job > out.txt` for 8 days), and a server that cleans up by date.
Home users with one computer never meet it.

**Until it is fixed:** mount with `vers=4.1` (0 wrong of 10).
From 7.1 on also: `echo 0 > /sys/kernel/debug/nfsd/delegated_timestamps` on the server (not tried).

## Model

`model/FrozenDate.tla`: one file, a client that opens, writes and closes, a backup that goes by the date.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 10 | the backup skips a changed file, 4 states |
| `fixed.cfg` | 51 | holds |

`model/Alive.tla`: A touches, B looks at the date. A is alive in every state.

| Config | States | Result |
|---|---|---|
| `alive-asis.cfg` | 12 | B calls A dead, 10 states |
| `alive-nfs41.cfg`, the date is never lent | 2 | holds |
| `alive-fixed.cfg`, the server takes the holder's newer date | 11 | holds |

## Trial fix

`fix-sketch.diff`: the server does not stop its own dates. When the client hands its date back, the existing check keeps the newer change date.
With it B is right, too, because "my own disk" is right again. Second half, for `touch`: when B asks, believe the client's date whenever it is newer.
Programs on the server itself still see the old date of a touched file, because they ask nobody.
A sketch, not a patch: the client's idea of the date can then differ a little from the server's, which the authors wanted to avoid.

## The cousin, known

`cp -p old.txt /nfs/`: the client keeps the old date for itself and hands it over later. The server is told to ignore dates that lie in the past, so it writes today's.
Here: `cp -p`, `cp -a`, `mv` from another disk, `tar x` and `install -p` lose the date every time (2 of 2 each), `rsync -a` and `touch -d` keep it.
On Ubuntu 6.17 and 7.0 the client even shows the old date while the server has today's. Reported on linux-nfs on July 20, 2026
("futimens() returns success without sending SETATTR"). Repairs were posted in September ("accept a backdated timestamp from a delegation holder")
and December ("stop proxying explicit utimensat times"), they are not in this tree.

## Run it

Needs root, `nfs-kernel-server`, python3, a throwaway machine. Server and client are one machine here, so the script switches off the short cut
that such a pair takes since 6.12 (`localio_enabled`). With it on, everything is right, and you would miss the fault.

    sudo python3 old_log.py 4.2 5
    sudo python3 old_log.py 4.1 5
    sudo python3 two_clients.py nfs 5
    sudo python3 two_clients.py nfs 5 vers=4.1
    sudo python3 alive.py touch nfs 3 - 45
    sudo python3 alive.py touch nfs 3 vers=4.1 45
    sudo python3 alive.py lock nfs 3              needs the package lockfile-progs, 7 minutes

By hand, two machines, `/export` on the server is `/nfs` on the client:

    server:  touch -d '8 days ago' /export/a.log; chmod 666 /export/a.log
    client:  while sleep 1; do date; done >> /nfs/a.log
    server, a minute later:  ls -l /export/a.log          the size grows, the date is 8 days old

## Your turn (no answers here)

1. The log has 100 lines and `find` runs with `-mmin -60` to list the jobs that are still alive. Write the table. What does the operator do next?
2. The program opens the log for reading **and** writing. Which row of the steps table changes?
3. B asks at a moment when A has one line that is not on the server yet. Which row of the beliefs table is right then? What does the server store?
