// turns A|B FOLDER ROUNDS SIZE : A locks, writes a new version, unlocks, then makes a folder as the signal. B waits for the signal, opens, locks, reads.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
static void die(const char *w) { printf("error %s: %s\n", w, strerror(errno)); exit(1); }
static void lock(int f, int type) { struct flock l = { .l_type = type, .l_whence = SEEK_SET }; if (fcntl(f, F_SETLKW, &l)) die("lock"); }
static void wait_for(const char *d) { struct stat s; while (stat(d, &s)) usleep(20000); }
int main(int c, char **v)
{
	int a = v[1][0] == 'A', rounds = atoi(v[3]); long size = atol(v[4]), n; char *b = malloc(size), f[300], s1[300], s2[300]; int old = 0, mixed = 0, good = 0;
	for (int i = 0; i < rounds; i++) {
		snprintf(f, 300, "%s/f%d", v[2], i); snprintf(s1, 300, "%s/written%d", v[2], i); snprintf(s2, 300, "%s/read%d", v[2], i);
		if (a) {
			int fd = open(f, O_CREAT | O_RDWR, 0666); if (fd < 0) die("create");
			memset(b, '0', size); if (write(fd, b, size) != size || fsync(fd) || close(fd)) die("write 0");
			fd = open(f, O_RDWR); lock(fd, F_WRLCK); if (pread(fd, b, 8, 0) != 8) die("read"); memset(b, '1', size);
			if (pwrite(fd, b, size, 0) != size) die("write 1");
			if (c > 5) fsync(fd);
			lock(fd, F_UNLCK); if (mkdir(s1, 0777)) die("signal");
			wait_for(s2); close(fd);
		} else {
			wait_for(s1); int fd = open(f, O_RDWR); if (fd < 0) die("open"); lock(fd, F_WRLCK); long got = 0, new = 0;
			while (got < size && (n = pread(fd, b + got, size - got, got)) > 0) got += n;
			for (long k = 0; k < got; k += 4096) new += b[k] == '1';
			lock(fd, F_UNLCK); close(fd); if (got == size && new * 4096 >= size) good++; else if (new) mixed++; else old++;
			if (mkdir(s2, 0777)) die("signal back");
		}
	}
	if (!a) printf("RESULT %d hand-overs of %ld bytes: right %d, old version %d, mixed %d\n", rounds, size, good, old, mixed); else printf("A done\n");
	return 0;
}
