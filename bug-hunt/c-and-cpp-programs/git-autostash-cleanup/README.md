# Git's clean-up deletes the work that --autostash put aside

Status: **reproduced on the newest Git** (b8df996a24, Dec 24, 2026) and on 2.43. No report found, see "Not checked".

## What you see

You have changes that are not committed. You run `git rebase --autostash main` or `git merge --autostash main` and
hit a conflict. Git has put your changes aside in a stash commit. You don't finish for 2 weeks. Then you do:

```
fatal: 'ea5a5ae8...' is not a stash-like commit
error: cannot store ea5a5ae8...
Successfully rebased and updated refs/heads/topic.
```

"Successfully", but your changes are gone from the disk.

## Two beliefs about one state

The state: a stash commit whose number is written only in `.git/rebase-merge/autostash` or `MERGE_AUTOSTASH`.

- **`git prune` (reachable.c, February 2024):** "Numbers in the rebase files are in use. I keep those objects."
- **`git repack --cruft` (builtin/pack-objects.c, May 2022):** "In use = branches, tags, reflogs, index. The rest is
  old, and after 2 weeks I leave it out of the new pack."
- **Automatic maintenance (odb/source-files.c):** "Geometric repacking uses cruft packs, so we don't have to prune
  separately." So the one program that knows about the rebase files is not run at all.

For `git merge --autostash` neither side knows: `MERGE_AUTOSTASH` is in no list.

| Change | Date |
|---|---|
| `git merge --autostash` keeps its stash in MERGE_AUTOSTASH (a03b55530a) | Apr 2020 |
| cruft packs with a 2-week limit (a7d493833f) | May 2022 |
| `git prune` learns the rebase files (bc7f5db896), repack does not | Feb 2024 |
| automatic maintenance uses the cruft way by default (452b12c2e0) | Feb 2026 |

## Steps

1. `notes` has the line "my work of today", not committed. `git rebase --autostash main` stops at a conflict in `f`.
   The stash commit is ea5a5ae8. `notes` is back to the old text.
2. Day 1: Git cleans up by itself. ea5a5ae8 is in no branch and 1 day old, so it goes into the cruft pack.
3. Day 15: Git cleans up again. ea5a5ae8 is older than 2 weeks. The new cruft pack is written without it, and the old
   pack is deleted.
4. `git rebase --continue`: the stash can't be applied and can't be stored. `notes` stays at the old text.

## Who meets it

- **Without doing anything special:** a rebase or merge with autostash stays unfinished for 2 weeks while Git is used in
  the same repository, for example in a second worktree. `rebase.autoStash = true` in the settings is enough, the option
  need not be typed. Leaving a rebase for 2 weeks is not an everyday thing.
- **On the same day:** `git gc --prune=now`, typed to free disk space.

| Same day, stash made a second ago | rebase | merge |
|---|---|---|
| `git gc --prune=now` | kept, but deleted if one plain `git gc` ran before | deleted |
| `git prune` | kept | deleted |
| `git repack -adq` | kept, but deleted if one plain `git gc` ran before | the same |

## Run it

Each script takes the folder of a built Git and works in its own temporary folder.

- `two-cleanups.sh`: the steps above. The 2 weeks are stood in for by moving the limit to 1 second.
- `automatic.sh`: only `git maintenance run --auto`, which Git starts by itself.
- `same-day.sh`: the table.

| | Git b8df996a24 | with trial-fix.diff |
|---|---|---|
| two-cleanups.sh, rebase | DELETED | there, work comes back |
| two-cleanups.sh, merge | DELETED | there, work comes back |
| automatic.sh, round 3 | DELETED | there |
| same-day.sh, 10 lines | 7 lines lose the stash | 0 |

## Model

`AutostashGc.tla`, checked with TLC.

- `knownbug.cfg`: the older bug that bc7f5db896 fixed. The model finds it, so it can find a real one.
- `today.cfg`: finds this bug in 8 states.
- `fixed.cfg`: 25 states, no error.

## AI rule of the project

Git's Documentation/SubmittingPatches: AI may help, but text that looks AI-made, or that the sender can't explain, is
rejected. So the report has to be written and understood by the person who sends it.

## Not checked

- The Git mailing list archive refuses automated reading, so an older report there may exist. Checked instead: a web
  search, the branches next and seen, and the pull requests at gitgitgadget/git. A GitHub project (loft, pull request
  1218) skips `git gc` while a merge or rebase is stopped, for this reason. It names no report to Git.
- Of Git's own tests, 10 files were run with both trial fixes: t3420, t5304, t5310, t5329, t5351, t6500, t7600, t7700,
  t7703 and t7704. All 572 tests pass. The rest of the suite was not run.
