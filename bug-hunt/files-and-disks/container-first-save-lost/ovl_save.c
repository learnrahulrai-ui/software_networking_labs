/* ovl_save FILE fdatasync|odsync|fsync|none     change an existing file, save it, then stop the disk below like a power cut.
 * DISK is any path on the file system that holds the upper folder.   ovl_save FILE HOW DISK  |  ovl_save FILE CHECK */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/types.h>
#define SHUTDOWN _IOR('X', 125, __u32)
static void die(const char *s) { perror(s); exit(1); }
int main(int c, char **v)
{
	char b[9] = ""; __u32 nolog = 2; int fd;
	if (c < 3) return 2;
	if (!strcmp(v[2], "CHECK")) {
		fd = open(v[1], O_RDONLY); if (fd < 0 || read(fd, b, 8) != 8) die("read");
		printf("RESULT: the file says \"%s\": %s\n", b, strcmp(b, "NEW SAVE") ? "the save is LOST" : "the save is there");
		return 0;
	}
	fd = open(v[1], O_RDWR | (strcmp(v[2], "odsync") ? 0 : O_DSYNC)); if (fd < 0) die("open");
	if (pwrite(fd, "NEW SAVE", 8, 0) != 8) die("write");
	if (!strcmp(v[2], "fdatasync") && fdatasync(fd)) die("fdatasync");
	if (!strcmp(v[2], "fsync") && fsync(fd)) die("fsync");
	printf("%s: returned success\n", v[2]); fflush(stdout);
	fd = open(v[3], O_RDONLY); if (ioctl(fd, SHUTDOWN, &nolog)) die("shutdown");
	return 0;
}
