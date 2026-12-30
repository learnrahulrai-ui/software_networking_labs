# With sparse checkout on, git switch, merge and pull overwrite your own new files

Status: **reproduced on the newest Git** (b8df996a24, Dec 24, 2026), on 2.43 and on 2.27. Not in 2.26.
**Probably reported already, not fixed:** see "Known?".

## What you see

You have a new file `src/notes.txt` that you haven't added yet. On `main` someone else added a file with that name.

```
$ git switch main
warning: The following paths were already present and thus not updated despite sparse patterns:
	src/notes.txt
Switched to branch 'main'
```

Git says "not updated". But the file now holds the other person's text. Yours is gone, and no copy is left in `.git`.
Without sparse checkout Git refuses: "untracked working tree files would be overwritten by checkout".

| Command | sparse checkout off | sparse checkout on |
|---|---|---|
| `git switch main`, `git checkout main` | refuses | **overwrites** |
| `git merge main`, `git pull` | refuses | **overwrites** |
| `git cherry-pick main`, `git rebase --autostash main` | refuses | **overwrites** |
| `git rebase main`, `git stash pop` | refuses | refuses |

## Two beliefs about one answer

The answer: `verify_absent()` says "a file of the user is in the way".

- **2009 (e800ec9d72, unpack-trees.c):** with sparse checkout the check is put off to a second loop. "Do the real check
  now". If it says no, the whole command stops.
- **March 2020 (681c637b4a, in Git 2.27):** "inability to sparsify or de-sparsify individual paths is **not an error, but
  just a warning**". True for `apply_sparse_checkout()`. But the put-off check stands in the same loop and was turned
  into a warning with it.
- **The writer, `check_updates()`:** "every path that is still in the list was checked."

The put-off check is skipped for paths outside the sparse area. So when it says no, the path is always one that Git is
about to write.

## Steps

| Step | code | newSkip | answer of the check | src/notes.txt |
|---|---|---|---|---|
| 1 | merged_entry(): new path, check put off | 1 | not asked | mine |
| 2 | loop 2: the path is in the sparse area | 0 | | mine |
| 3 | loop 2: the real check | 0 | "in the way" | mine |
| 4 | loop 2: only a warning, go on | 0 | dropped | mine |
| 5 | check_updates() writes the file | 0 | | **theirs** |

## Who meets it

- Everyone who uses `git sparse-checkout`, in cone mode or not. `scalar clone` turns it on by itself, and so does
  `git clone --sparse`. That is mostly people with a very large repository. How many is not known.
- They need a file of their own, not added yet, with the same name as a file that the other branch adds. Everyday
  cases: a config file, a generated file, notes, a file copied over from a colleague.

## Known?

A mail to the Git list of June 17, 2026 has the title "Bug: Checkout in sparse mode can overwrite...". It turned up in a
web search. It was **not opened**, because the list's archive does not allow automated reading. **Read it before you do
anything.** On Dec 24, 2026 the code is unchanged in master, next and seen. So a fix may still be welcome.

## Run it

- `switch.sh <folder of a built git, or - for the installed one>`: the table above, 10 lines, a few seconds.
- `../random-tests/nothing-lost.py <folder of a built git> <first seed> <seconds>`: how it was found. Random everyday commands, every typed line
  is unique, and after each safe command every line must still be somewhere.
  `SPARSE=1` in front turns sparse checkout on from the start.

| Random commands, up to 50 steps a round | rounds | a new file of the user was overwritten |
|---|---|---|
| newest Git, no sparse checkout | 385 | 0 |
| newest Git, sparse checkout on | 327 | about 24 |
| the same rounds with trial-fix.diff | 314 | 0 |

"About", because 2 of the 26 losses in that run are of another kind: a staged version that was replaced by a later one.
In one round with the fix the test found the [autostash bug](../git-autostash-cleanup/README.md) by itself.

| Git | sparse checkout on: my file is kept |
|---|---|
| 2.26.0 | 5 of 5 commands |
| 2.27.0, 2.43.0, b8df996a24 | 0 of 5 |
| b8df996a24 with trial-fix.diff | 5 of 5 |

## Model

`SparseUntracked.tla`, checked with TLC. Two rules: my file stays, and the message is true.

- `knownbug.cfg`: no second check at all. The model finds it.
- `today.cfg`: finds this bug in 4 states.
- `fixed.cfg` and `not-sparse.cfg`: no error.

## Checked and not checked

- One neighbour is known to the Git developers: when a tracked file is replaced by a folder with new files, `git stash`
  deletes these files. t3903 has it as a known breakage ("stash file to directory").
- With trial-fix.diff 23 files of Git's own tests pass, 1,075 tests, all the sparse ones among them. No test of today
  covers this case, so a report needs a new test in t1011 or t1091.
- The rest of the test suite was not run.
- Git's AI rule: careful help is allowed, text that looks AI-made or that the sender can't explain is rejected.
