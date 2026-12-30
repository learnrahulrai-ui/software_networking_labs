# Worksheet: the rescue that rescues nothing

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "make the best effort to recover **as many objects as possible**" (git-unpack-objects manual)
   - At which moment is an object recovered: when it is read, or when the program ends?
   - Which calls in builtin/unpack-objects.c end the program at once? Count them.
2. Phrase: "**no object is written** to the main object database **before** the transaction is committed" (e928a32355)
   - Good for `git add`. Name a command where it is bad, and say why.
   - What runs when the program ends early? Search for `atexit`.
3. Phrase: "die(\"early EOF\")"
   - Does it look at `recover`?

## Value table

Pack with 5 objects, the file ends inside object 4.

| Step | objects in the temporary folder | objects in `.git/objects` | program |
|---|---|---|---|
| object 1 read | | | |
| object 2 read | | | |
| object 3 read | | | |
| object 4: file ends | | | |
| after the exit handler | | | |

Fill it twice: once for the code before e928a32355, once after. Which row differs?
