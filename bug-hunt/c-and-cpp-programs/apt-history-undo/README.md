# apt history-undo and history-rollback go the wrong way

Status: **reproduced on a fresh Ubuntu 26.04 LTS with its own apt 3.2.2**, and on apt 3.3.9 (Dec 4, 2026, the newest in
Ubuntu's archive). No report found, but the bug trackers could not be searched (see below).

## What you see

**1. Undoing a reinstall removes the package**, and everything that needs it.

```
$ apt reinstall ca-certificates
$ apt history-undo 2
REMOVING:
  ca-certificates
```

**2. Undoing an upgrade changes nothing. Redoing it goes back to the old version.** `tar` in the Ubuntu test:

| Command | exit | version before | version after | expected |
|---|---|---|---|---|
| `apt install --only-upgrade tar` | 0 | 4 | 4ubuntu0.5 | 4ubuntu0.5 |
| `apt history-undo 4` | 0 | 4ubuntu0.5 | **4ubuntu0.5** | 4 |
| `apt history-redo 4` | 0 | 4ubuntu0.5 | **4** | 4ubuntu0.5 |

**3. Both together in `history-rollback`**, "go back to the time right after step 6":

| Step | perl | git (needs perl) | gpgv |
|---|---|---|---|
| 6. `apt install tree` | installed | installed | 4ubuntu3 |
| 7. `apt reinstall perl` | installed | installed | 4ubuntu3 |
| 8. `apt install --only-upgrade gpgv` | installed | installed | 4ubuntu3.2 |
| `apt history-rollback 6` | **removed** | **removed** | **4ubuntu3.2** |
| expected | installed | installed | 4ubuntu3 |

## Two beliefs about one line in the log

`/var/log/apt/history.log` holds one line for each kind of change.

- **The writer (apt-pkg/deb/dpkgpm.cc, May 23, 2011, 97be52d43):** `Reinstall: perl:amd64 (5.40)` means "perl was there, and it
  stays, in the same version". `Upgrade: tar:amd64 (4, 4ubuntu0.5)` means "from the first to the second".
- **The reader (apt-private/private-history.cc, October 2, 2025, a65dca5d5):**
  - ReflectKind() puts Install and Reinstall in one case: "it came with this step, so the opposite is Remove".
  - InvertChange() swaps the two versions of an upgrade, "so the target is the second one". AppendChange() installs the
    **first** one, "the version of the entry".

For Install and Remove there is only one version, so the first one is right. Apt's own test for undo uses only install and
remove.

## Values in step 2

| Function | kind | first version | second version | what is installed |
|---|---|---|---|---|
| log line | Upgrade | 4 | 4ubuntu0.5 | |
| undo: InvertChange() | Downgrade | 4ubuntu0.5 | 4 | |
| undo: AppendChange() | Downgrade | **4ubuntu0.5** | 4 | first = already there, nothing happens |
| redo: AppendChange() | Upgrade | **4** | 4ubuntu0.5 | first = the old one |

## Who meets it

- Everybody who types `apt history-undo`, `history-redo` or `history-rollback` for a reinstall or an upgrade. The settings are
  the default ones.
- Ubuntu 25.10 (3.1.6), 26.04 LTS (3.2.0, 3.2.2), 26.10 (3.3.3) and the coming 27.04 (3.3.7). Not Ubuntu 24.04.
- Without `-y` apt shows the packages under "REMOVING" and asks first. So a careful reader can stop the removal. The undo of
  an upgrade says "tar is already the newest version" and ends with 0.
- An old version is often gone from the archive. Then a right undo of an upgrade would stop with an error. For the first
  upgrade after a release, the old one is still there.

## Run it

- `ubuntu-2604.sh <new empty folder>`: builds a real, small Ubuntu 26.04 LTS in the folder and does all 3 cases. About 1 minute.
- `undo.sh <apt build folder, or - for the installed apt>`: the same with 3 tiny packages in an own small root. About 15 seconds.

Control: the same commands with trial-fix.diff on apt 3.3.9. Case 1 keeps the package, case 2 goes back and forth, case 3 keeps
`lib` and `tool` and takes `other` back.

Random commands (`../random-tests/apt-commands.py`), 96 rounds each, same start values:

| apt 3.3.9 | "undo" left other packages or versions than before |
|---|---|
| as released | 7 rounds |
| with trial-fix.diff | 0 rounds |

A neighbour that the fix does not touch: when a step removed an automatic package, undo brings it back as a manual one, so
`apt autoremove` leaves it there. The log line for a removal doesn't hold that mark. 8 rounds.

## Model

`History.tla`, one package, at most 4 changes. Rule: after a rollback the package is as it was at that time.

| Config | Result |
|---|---|
| `knownbug.cfg`, a mistake put in on purpose (the newest entry counts, not the oldest) | found |
| `today-reinstall.cfg` | violated after install, reinstall, back |
| `today-upgrade.cfg` | violated after install, upgrade, back |
| `fixed.cfg` | no error in 371 states |

## Checked and not checked

- The change logs from 3.2.0 to 3.3.9 name no fix.
- Four web searches found no report. **Launchpad and the Debian bug tracker refuse automated reading, and
  salsa.debian.org can't be reached from here.** So look there before you report: apt's bug lists on Launchpad and at Debian, and the
  file private-history.cc in apt's main branch.
- Apt's own test-history doesn't run here, with or without the fix (its `sq` helper is too old in Ubuntu 24.04). A report needs a
  test with a reinstall and an upgrade.
- AI rule: apt's SECURITY.md asks, for security reports, that you understand and reproduce the report yourself, keep it short and use your own
  words. Debian voted in 2026 to neither endorse nor forbid AI tools. A person has to review the work, and naming the tool is
  encouraged, not required (https://www.debian.org/vote/2026/vote_002).
