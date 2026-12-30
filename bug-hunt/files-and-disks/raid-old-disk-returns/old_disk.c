/*
 * old_disk.c - a mirror with marks, in 150 lines.
 *
 * Three disks A, B, C.  A is always in the array.  B and C take turns.
 * Fill in the two TODO blocks.  The program compiles and runs without them.
 *
 *     gcc -Wall -O2 old_disk.c -o old_disk && ./old_disk
 */
#include <stdbool.h>
#include <stdio.h>

#define CHUNKS 4

enum { A, B, C, DISKS };
static const char name[] = "ABC";

struct disk {
	int data[CHUNKS];	/* what the disk holds */
	int event;		/* last event number the disk saw */
	bool half_copied;	/* left in the middle of a full copy */
};

static struct disk disk[DISKS];
static int second;		/* disk in the second place, or -1 */
static bool in_sync;		/* is that disk complete? */
static bool mark[CHUNKS];	/* "the missing disk did not get this write" */
static int event;		/* the array's event number */
static int cleared;		/* event number written down when marks go away */
static bool full_copy;		/* copy everything, ignore marks. Memory only */

static void show(const char *step)
{
	int c;

	printf("%-28s event %2d cleared %2d  marks ", step, event, cleared);
	for (c = 0; c < CHUNKS; c++)
		putchar(mark[c] ? 'x' : '.');
	for (int d = 0; d < DISKS; d++) {
		printf("  %c:", name[d]);
		for (c = 0; c < CHUNKS; c++)
			printf("%d", disk[d].data[c]);
	}
	printf("\n");
}

static void write_chunk(int c, int value)
{
	disk[A].data[c] = value;
	if (second >= 0 && in_sync) {
		disk[second].data[c] = value;
		if (cleared < event)
			cleared = event;
	} else {
		mark[c] = true;
	}
}

static void leave(void)
{
	if (!in_sync && full_copy)
		disk[second].half_copied = true;
	second = -1;
	in_sync = false;
	disk[A].event = ++event;
}

/* May disk d use the marks, or does it need a full copy? */
static bool may_use_marks(int d)
{
	/*
	 * TODO 1: the kernel's rule today is only this:
	 *     not brand new, not half copied, not older than "cleared".
	 * Is the rule wrong, or is the number wrong?  Decide, then change
	 * this function or the one below.  Not both.
	 */
	return disk[d].event > 0 && !disk[d].half_copied &&
	       disk[d].event >= cleared;
}

static void join(int d)
{
	if (!may_use_marks(d))
		full_copy = true;
	printf("  %c joins with event %d: %s\n", name[d], disk[d].event,
	       full_copy ? "full copy" : "only marked chunks");
	second = d;
	in_sync = false;
	disk[A].event = disk[d].event = ++event;
}

/* Copy chunks 0 .. upto-1 to the joining disk. */
static void rebuild(int upto)
{
	int copied = 0;

	for (int c = 0; c < upto; c++) {
		if (full_copy || mark[c]) {
			disk[second].data[c] = disk[A].data[c];
			copied++;
		}
		/*
		 * TODO 2: the mark goes away here.  Who else was still
		 * counting on it?  What has to be written down first?
		 */
		mark[c] = false;
	}
	printf("  %d of %d chunks copied\n", copied, upto);
	if (upto == CHUNKS) {
		in_sync = true;
		full_copy = false;
		disk[second].half_copied = false;
		disk[A].event = disk[second].event = ++event;
	}
}

static void restart_with_only_A(void)
{
	full_copy = false;
}

static void start(void)
{
	for (int d = 0; d < DISKS; d++)
		disk[d] = (struct disk){ .event = d == C ? 0 : 18 };
	for (int c = 0; c < CHUNKS; c++)
		mark[c] = false;
	event = cleared = 18;
	second = B;
	in_sync = true;
	full_copy = false;
}

static void verdict(void)
{
	bool same = true;

	for (int c = 0; c < CHUNKS; c++)
		same &= disk[A].data[c] == disk[second].data[c];
	printf("  array says all good.  A and %c are %s\n\n", name[second],
	       same ? "the SAME" : "DIFFERENT");
}

int main(void)
{
	printf("Run 1: half a rebuild, then a restart\n");
	start();
	write_chunk(1, 1);		show("write 1 to chunk 1");
	leave();			show("B leaves");
	write_chunk(1, 2);		show("write 2 to chunk 1");
	join(C); rebuild(CHUNKS / 2);	show("C joins, half rebuilt");
	leave();			show("C leaves");
	restart_with_only_A();		show("restart with A");
	join(B); rebuild(CHUNKS);	show("B returns");
	verdict();

	printf("Run 2: B leaves and comes straight back (must stay quick)\n");
	start();
	write_chunk(1, 1);		show("write 1 to chunk 1");
	leave();			show("B leaves");
	write_chunk(1, 2);		show("write 2 to chunk 1");
	join(B); rebuild(CHUNKS);	show("B returns");
	verdict();
	return 0;
}
