# Git 2.98's rescue option saves nothing from a cut pack

Status: **reproduced.** First bad commit e928a32355 (Nov 18, 2026), released in Git 2.98 (Dec 21, 2026). No report found,
see "Not checked".

One of the hunt's bans is close: "recovery paths". This one is not error handling inside the program. It is an option a
user types to get data back. The user decides if it counts.

## What you see

A pack file is damaged: the disk was full, or a copy stopped. You type the command that is made for this:

```
git unpack-objects -r < damaged.pack
```

| Pack of 62 objects | Git 2.43 | e928a32355^ | e928a32355 | b8df996a24 | with trial-fix.diff |
|---|---|---|---|---|---|
| last tenth missing | 55 saved | 55 | 0 | 0 | 55 |

One wrong byte, tried at 20 places in the pack (`one-bad-byte.sh`), 2.43 against b8df996a24:

- 16 places: both save the same, 49 or 61 objects.
- 4 places: 2.43 saves 9, 18, 24 and 55. The new Git saves 0 each time.

## Two beliefs about one state

The state: objects that were read well before the program dies.

- **`-r` (2006):** "keep going and make the best effort to recover as many objects as possible". Each object counts.
- **Object transaction (November 2026):** "no object is written to the main object database before the transaction is
  committed". If the program dies, all of it is thrown away.

In between is `die("early EOF")`. Before November the objects were already on the disk at that moment.

20 years between the option and the change.

## Steps

1. The pack says 62 objects. The last tenth of the file is missing.
2. Objects 1 to 55 are read and written into `.git/objects/tmp_objdir-transaction-XXXXXX/`.
3. Object 56: the file ends. `die("early EOF")`.
4. The exit handler deletes the temporary folder with all 55 objects.
5. `.git/objects` is empty. The same command saved 55 before.

## Who meets it

Someone with a damaged repository and no second copy, on Git 2.98. Rare, but it's the moment the option exists for. The
pack itself is not changed, so an older Git still gets the objects, if the pack was kept.

## Run it

- `cut-pack.sh <folder of a built Git>`
- `one-bad-byte.sh <folder of an old Git> <folder of a new Git>`

## Model

`UnpackRecover.tla`, checked with TLC. `today.cfg` finds the problem in 3 states. `fixed.cfg`: 27 states, no error.

## AI rule of the project

Git's Documentation/SubmittingPatches: AI may help, but text that looks AI-made, or that the sender can't explain, is
rejected.

## Not checked

- The Git mailing list archive refuses automated reading. Checked instead: a web search, the branches next and seen, and
  the pull requests at gitgitgadget/git.
- Of Git's own tests, 10 files (572 tests, t5351 for unpack-objects among them) pass with the trial fix. The rest of the
  suite was not run.
