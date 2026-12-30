# Worksheet: the change that is in no stash

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "Having **only the destructive action recurse** is likely to be surprising behaviour" (message of 556895d0c8)
   - List every inner command that `git stash push` starts. Which of them are destructive?
   - Which of them read `submodule.recurse`?
2. Phrase: "**When keeping staged entries**, we need to reset the working directory to match the state of our index"
   (builtin/stash.c)
   - Whose working directory?
   - What does `git checkout <tree> -- :/` do with a submodule when the setting is on?
3. Phrase: "t3906: stash push with submodule.recurse=true **preserves dirty submodule worktree**"
   - Which options does the test not use?

## Value table

You changed app.c and lib/code.c. Setting on.

| Inner command | app.c | lib/code.c | stash holds |
|---|---|---|---|
| before | | | |
| save | | | |
| reset --hard | | | |
| checkout | | | |

Fill it in three times: plain, with `-k`, and with `-k` and the setting off. Which row differs?

## Code

`git grep -n "strvec_pushl(&cp.args" builtin/stash.c`. Then look for the same pattern in builtin/merge.c and bisect.c.
