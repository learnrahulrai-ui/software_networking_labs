# How this bug hunt works

Dec 30, 2026. Numbers were counted that day in the source of mainline Linux f69035c81d7 unless a line says otherwise.

## The kind of bug

Two pieces of code hold two beliefs about one value.

- Part A alone: right
- Part B alone: right
- Together, after ordinary steps: wrong

It must cost something real: data lost or silently wrong, the wrong process killed, or something stuck forever.

## Why: other people's AI agents hunt too

- Kernel changes since July: 64,748. With an "Assisted-by" tag: 6,308 = 10%.
- December: 394 such changes, 365 touch 1 area, 29 touch more = 7%. Fewer look where two areas meet.
- Fixes since Nov 1: 11,639. For bugs born since July: 1,087 = 9%. For bugs from the first import in 2005 or before: 210 = 2%.
- "Stuck forever" was 0.9% of the properties checked in one large study of AI model checking (arXiv 2607.25333).

## What is left out

GPU. Security. Every language except C, C++ and assembly. Off by one, offsets, lengths, the start or end of a structure,
edge cases. Start and stop, suspend and resume, resets, kills, recovery paths. Anything a static analyzer finds, missing
return checks, leaks, reference counts, counters, logs, bot or unit test failures, trivial tests, backports. Rare setups,
speed, and anything a product manager can dismiss. More memory ordering. More than 5 of one kind in 10 hours.

## Ways to search

1. **New change + old reader.** Take a change from the last 30 to 60 days that gives a value a new meaning. List the readers
   it did not touch, oldest first. What do they still believe?
2. **Broken promises.** Kernel comments hold sentences like "nobody else can" and "will be called again later". A search for
   such phrases finds 2,820. Turn the clear ones into checks that shout when they are false, switch on many optional
   features together, run ordinary work.
3. **Workarounds.** Programs step around kernel bugs and leave a comment. A search in 9 C projects found 7, in systemd and
   LVM. Someone already paid for each of those bugs.
4. **Two roads, one job.** Read one file by read(), mmap and io_uring. One answer is right, two answers are a bug.
5. **Two witnesses.** Ask the file system, RAID and the disk the same question in the same moment.
6. **Pairs nobody tried.** 20 optional features make 20 x 19 / 2 = 190 pairs.
7. **Stretch the hand-over.** Add a small wait right after "I gave the job away".
8. **Twins.** After a fix, look for who copied the old code.
9. **Listen for the quiet.** Every second, look at every queue: work waiting = 1, workers awake = 0, timers set = 0.

Ideas 4 to 7 and 9 are not tried yet.

## How to take one phrase apart

1. Write the phrase of the code that carries the belief.
2. Write two or three lines of attack on it, not one.
3. Write every variable and its value at each step.
4. Say which step is hard, and why.
5. Say how you got there, with the numbers.
6. Read it all a second time.

## What counts as proof

- The model finds the problem, and stops finding it with the fix.
- The unchanged program shows it on one machine.
- A control run beside it does not.
- Someone searched for an older report, and says what could not be opened.
