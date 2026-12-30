# Worksheet: the old disk comes back

No answers here. Fill the gaps yourself, then run `old_disk.c`.

## 1. Read these phrases

Write two or three ways to attack each one.

| Phrase | Where | Your attacks |
|---|---|---|
| "we can accept an older device, but not too old" | `md.c super_1_validate()` | |
| "We are possibly going to clear some bits, so make sure that events_cleared is up-to-date" | commit a0da84f35b25 | |
| "we don't need a full recovery if this was recently any drive of the array" | `raid1.c raid1_add_disk()` | |

Questions for each phrase:
- Which number decides it?
- Who writes that number? List every place.
- Who should write it and doesn't?

## 2. Track every variable

Chunk 2 only. A stays. B leaves at event 18.

| Step | A | B | C | Mark | events_cleared | B's event number |
|---|---|---|---|---|---|---|
| Write 1 | 1 | 1 | - | no | 18 | 18 |
| B leaves | | | | | | |
| Write 2 | | | | | | |
| C joins, chunk 2 copied | | | | | | |
| C leaves at 50 % | | | | | | |
| Restart with A | | | | | | |
| B returns | | | | | | |

- Which step is the hard one? Why?
- Change one value in the table so that B is refused. Which one, and at which step?

## 3. Variations

1. C finishes, then one write, then C leaves. Accepted or refused?
2. C finishes, no write, C leaves. Accepted or refused?
3. C leaves at 50 %, no restart. What saves you, and where does it live?
4. 127 chunks of 1 MiB, 1 marked, disk speed 100 MB/s. How long should the quick rebuild take?
   How long should the full one take? What does a 6 ms rebuild tell you?
5. `mismatch_cnt` shows 2048. How many MiB is that?

## 4. The program

`old_disk.c` compiles as it is and prints a table. Two functions are marked TODO.
Make both runs end with SAME. Run 2 must still copy only 1 chunk.

    gcc -Wall -O2 old_disk.c -o old_disk && ./old_disk
