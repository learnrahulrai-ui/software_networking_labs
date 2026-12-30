# git stash --keep-index deletes your changes inside a submodule

Status: **reproduced on the newest Git** (b8df996a24, Dec 24, 2026), on 2.52 and on 2.43. No report found.

## What you see

Your project `app` has the submodule `lib`, and `submodule.recurse = true` is set. You changed `app.c` and `lib/code.c`.

```
$ git stash push --keep-index
Saved working directory and index state WIP on topic: 3174d9c lib v1
```

`app.c` is in the stash. The change in `lib/code.c` is gone. It is in no stash, not in the file, and Git says nothing.
`git stash pop` does not bring it back.

| Command, with submodule.recurse = true | `app.c` | `lib/code.c` |
|---|---|---|
| `git stash push`, also with `-u` | in the stash | in the file |
| `git stash push --keep-index` (`-k`) | in the stash | **lost** |

With `submodule.recurse = false` nothing is lost.

## Two beliefs about one setting

- **July 2019 (b932f6a5e8, builtin/stash.c):** to keep the staged files, stash starts `git checkout --no-overlay <tree>
  -- :/`. "It puts back the files of this project."
- **October 2019 (556895d0c8, builtin/stash.c):** "git stash push does not recursively stash submodules, but if
  submodule.recurse is set, it may recursively reset --hard them." The repair adds `--no-recurse-submodules` to the
  inner `git reset --hard`. "Now stash never goes into submodules."

3 months apart, 30 lines apart. The inner `git checkout` also reads the setting, and it was not repaired.

## Steps

| Step | inner command | goes into lib? | app.c | lib/code.c | stash |
|---|---|---|---|---|---|
| 1 | save | no | mine | mine | app.c |
| 2 | `reset --hard --no-recurse-submodules` | no | old | mine | app.c |
| 3 | `checkout --no-overlay <tree> -- :/` | **yes** | old | **old** | app.c |

## Who meets it

- People with submodules who set `submodule.recurse = true` and use `git stash -k`. The Git manual offers the setting for
  daily work with submodules. How many they are is not known.
- `git stash -k` is typed to test only the staged part. Many hook scripts run it before a commit, so it can also happen
  without typing it.

## Run it

`stash.sh <folder of a built git, or - for the installed one>`: 8 commands, setting off and on, a few seconds.

| Git | lines with LOST, of 16 |
|---|---|
| 2.43.0, 2.52.0, b8df996a24 | 1, always `stash push -k` with the setting on |
| b8df996a24 with trial-fix.diff | 0 |

## Model

`StashKeep.tla`, checked with TLC. Rule: each change is in a file or in the stash.

- `knownbug.cfg`: plain stash before October 2019. The model finds it.
- `today.cfg`: finds this bug in 4 states.
- `plain-stash.cfg` and `fixed.cfg`: no error.

## Checked and not checked

- Same code in Git's branches next, seen and jch on Dec 24, 2026.
- With this trial fix and the one of the [next page](../git-switch-submodule-new-file/README.md) together, 19 files of
  Git's own tests pass, 1,215 tests. t3906 has two tests for plain stash and none for `-k`, so a report needs a new one.
- Searched: two web searches and the pull requests at gitgitgadget/git. The mailing list archive refuses automated
  reading.
- Git's AI rule: careful help is allowed, text that looks AI-made or that the sender can't explain is rejected.
