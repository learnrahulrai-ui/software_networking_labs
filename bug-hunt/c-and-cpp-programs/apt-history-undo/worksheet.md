# Worksheet: the undo that removes

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "**log reinstall** commands in history.log" (97be52d43, 2011)
   - Which question did this line answer in 2011? Who read it?
   - Write down what is true before and after such a step.
2. Phrase: "**ReflectKind**" (apt-private/private-history.cc)
   - Write a table: kind, state before, state after, opposite. Is there a kind whose opposite is itself?
3. Phrase: "**std::swap**(inverse.currentVersion, inverse.candidateVersion)"
   - What do the two names mean before the swap? What do they mean after it?
   - Which of the two does the next function read? Is that right for all six kinds?
4. Phrase: "**effective change**" (DoHistoryRollback)
   - A package has three entries after the chosen time. Which one counts, and why?

## Value table

| Log line | kind | first | second | after InvertChange: kind, first, second | installed by AppendChange |
|---|---|---|---|---|---|
| Install: a (1) | | | | | |
| Reinstall: a (1) | | | | | |
| Upgrade: a (1, 2) | | | | | |
| Downgrade: a (2, 1) | | | | | |
| Remove: a (1) | | | | | |

Fill in the last column twice: once for undo, once for redo. Mark the rows where it is wrong.

## Code

`apt-private/private-history.cc` (527 lines) and `OpenLog()` in `apt-pkg/deb/dpkgpm.cc`. Then open `test/integration/test-history`
and list the kinds that it uses.
