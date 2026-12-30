# Worksheet: the output that never arrived

Read `src/conn_sock.c` lines 315 to 344 and `src/ctr_stdio.c` lines 18 to 85 in conmon 91719a2 first. No solution here.

## 1. Phrases, and ways to attack each

**"the client is not keeping up"**
- Who can the client be? List three commands a person types where the client is not a person.
- How would conmon tell a slow client from a dead one? What does it look at today?

**"Drop this message"**
- What does the receiver see in place of the message? Is there a number, a length or a mark that shows a gap?
- Which exit code does the person get?

**"the log file still has it"**
- Find the call that starts `podman exec`. Which log does it ask for?
- Find two more ways to have no log.

**"a message is sent as a whole or not at all"**
- True. Which question does it answer? Which question does it leave open?

**"stall the whole main loop"**
- Write down what else the loop does. Which of these must go on when one client is slow? Which one should wait?

## 2. Fill in the table

Container writes 5 pieces. Pipe holds 2, socket holds 2. The reader takes one piece for every three conmon moves.

| Step | Next piece | Pipe | conmon holds | Socket | Reader has |
|---:|---:|---|---|---|---|
| 0 | 1 | | | | |
| 1 | | | | | |
| 2 | | | | | |
| … | | | | | |

At which step is the first piece gone? Which variable would have to be different at the step before?

## 3. Two promises at once

- Promise A: what arrives has no hole.
- Promise B: conmon notices the end of the container even if the client never reads.
- The code before December 3 kept one of them, the code after keeps the other. Which is which?
- Write one rule for "socket is full" that keeps both. Put it into `AttachOutput.tla` as a new `Mode` before you look at `pause`.

## 4. How hard is each part

- Easy: section 1. Medium: the table. Hard: promise B at the very end, when the container is gone and data is still in the pipe.
  Read `drain_stdio()` for that.
