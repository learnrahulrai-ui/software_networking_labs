# git switch --recurse-submodules overwrites your new files inside a submodule

Status: **reproduced on the newest Git** (b8df996a24, Dec 24, 2026) and on 2.43. No report found.

## What you see

`app` has the submodule `lib`. On `main` it stands at v2, which has a new file `notes.txt`. You are on `topic`, where it
stands at v1. You wrote your own `lib/notes.txt` and haven't added it.

```
$ git switch --recurse-submodules main
Switched to branch 'main'
```

`lib/notes.txt` now holds the text of the library. Yours is gone, without a word. In the main project, and in the
submodule itself with `git checkout`, Git refuses: "untracked working tree files would be overwritten".

| Command, with submodule.recurse = true | your new `lib/notes.txt` | your change in `lib/code.c` |
|---|---|---|
| `git switch`, `git checkout`, `git checkout -B` | **lost** | Git refuses |
| `git checkout -m` | **lost** | Git refuses |
| `git reset --keep` | **lost** | Git refuses |
| `git merge`, `git rebase`, `git pull` | kept | kept |

## Two beliefs about one check

- **The trial run (submodule.c, submodule_move_head(), March 2017, 6e3c1595c6):** `git read-tree -n -m old new` inside the
  submodule, "it fails if something is in the way".
- **read-tree (unpack-trees.c, verify_absent_1()):** without `-u` "I don't touch files, so I need not look at them". New
  files of the user are not checked at all.
- **The write (unpack-trees.c and entry.c):** "force = 1, everything was checked." So the submodule gets `read-tree -u
  --reset`, which overwrites without asking.

Changes in tracked files are found, because that check does not ask for `-u`. Only new files slip through.

## Steps

| Step | command in lib | looks at new files? | lib/notes.txt |
|---|---|---|---|
| 1 | `read-tree -n -m v1 v2` (trial) | no | mine |
| 2 | says "fine" | | mine |
| 3 | `read-tree -u --reset v2` (write) | no, by design | **from the library** |

## Who meets it

- People with submodules who set `submodule.recurse = true` or type `--recurse-submodules`.
- They need a new file of their own in the submodule, with the same name as a file that the other version has.
- How many they are is not known.

## Run it

- `switch-commands.sh <folder of a built git, or - for the installed one>`: 9 commands, 2 cases. Newest Git: 5 of 18 lines say
  LOST. With trial-fix.diff: 0.
- `empty-folder.sh`: a neighbour, not repaired by the trial fix. When the submodule folder is empty and you put a file
  there, `git submodule update --init` overwrites it, if the submodule was cloned before (cases E and H). In a fresh
  clone it refuses (case F). It uses `git checkout -f` for a submodule that is not checked out.

## Model

`SwitchInto.tla`, checked with TLC. Rule: my file stays.

- `knownbug.cfg`: a trial run that is blind for changed files. Git does not have this bug, it only shows that the model can
  find one.
- `today.cfg`: finds this bug in 3 states.
- `fixed.cfg`: no error.

## Checked and not checked

- Same code in Git's branches next, seen and jch on Dec 24, 2026.
- 19 files of Git's own tests pass with the fix, 1,215 tests.
- The random test that found it still shows other losses around submodules with the fix in place. Most of them start from
  the empty folder above. They were not all explained.
- Searched: two web searches. The mailing list archive refuses automated reading.
- Git's AI rule: careful help is allowed, text that looks AI-made or that the sender can't explain is rejected.
