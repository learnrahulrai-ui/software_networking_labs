/* lost_save FILE NONE|DEFRAG      ext4: save one block with fdatasync() right after online defragmentation, then stop the disk.
 * Run on a scratch ext4 file system. Prints "saved". After the next mount: lost_save FILE CHECK */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/types.h>

struct move_extent { __u32 reserved, donor_fd; __u64 orig_start, donor_start, len, moved_len; };
#define EXT4_IOC_MOVE_EXT _IOWR('f', 15, struct move_extent)
#define SHUTDOWN _IOR('X', 125, __u32)
#define BLOCKS 64
#define TARGET 10
static char buf[4096];
static void die(const char *s) { perror(s); exit(1); }

int main(int c, char **v)
{
	char donor[4096]; __u32 nolog = 2; int fd, d, i;
	if (c < 3) return 2;
	if (!strcmp(v[2], "CHECK")) {
		fd = open(v[1], O_RDONLY);
		if (fd < 0 || pread(fd, buf, 4096, TARGET * 4096L) != 4096) die("read");
		printf("RESULT: the saved block is %s\n", buf[0] == 'N' ? "there" : "LOST, the old one is back");
		return buf[0] != 'N';
	}
	fd = open(v[1], O_CREAT | O_TRUNC | O_RDWR, 0644); if (fd < 0) die("open");
	memset(buf, 'o', 4096);
	for (i = 0; i < BLOCKS; i++) if (pwrite(fd, buf, 4096, i * 4096L) != 4096) die("write");
	if (fsync(fd)) die("fsync");
	sync(); sleep(1);
	if (!strcmp(v[2], "DEFRAG")) {                  /* the same call that e4defrag makes */
		snprintf(donor, sizeof donor, "%s.donor", v[1]);
		d = open(donor, O_CREAT | O_TRUNC | O_RDWR, 0644); if (d < 0) die("donor");
		if (fallocate(d, 0, 0, BLOCKS * 4096L)) die("fallocate");
		struct move_extent m = { .donor_fd = d, .len = BLOCKS };
		if (ioctl(fd, EXT4_IOC_MOVE_EXT, &m)) die("move");
		printf("moved %llu blocks\n", (unsigned long long)m.moved_len);
		sync_file_range(fd, 0, BLOCKS * 4096L, 7);
		close(d); unlink(donor);
	}
	memset(buf, 'N', 4096);
	if (pwrite(fd, buf, 4096, TARGET * 4096L) != 4096) die("write");
	if (fdatasync(fd)) die("fdatasync");
	printf("saved: fdatasync() returned success\n"); fflush(stdout);
	d = open(v[1], O_RDONLY); if (ioctl(d, SHUTDOWN, &nolog)) die("shutdown");   /* power cut */
	return 0;
}
