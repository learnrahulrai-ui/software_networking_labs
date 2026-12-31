// rworker FOLDER HOST PORT NAME : does file calls on the share, told line by line by the test on the host: "OP NAME OFFSET LENGTH CHAR"
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/tcp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>
static int lock(int f, int type) { struct flock l = { .l_type = type, .l_whence = SEEK_SET }; return fcntl(f, F_SETLKW, &l); }
int main(int c, char **v)
{
	struct sockaddr_in a = { .sin_family = AF_INET, .sin_port = htons(atoi(v[3])) }; inet_pton(AF_INET, v[2], &a.sin_addr); int s = -1, one = 1;
	for (int i = 0; i < 200; i++) { s = socket(AF_INET, SOCK_STREAM, 0); if (!connect(s, (void *)&a, sizeof a)) break; close(s); s = -1; usleep(200000); }
	if (s < 0) { printf("no host\n"); return 1; }
	setsockopt(s, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one); FILE *in = fdopen(s, "r"); dprintf(s, "%s\n", v[4]); chdir(v[1]);
	char line[300], op[20], name[100], ch; long off, ln; static char b[1 << 20];
	while (fgets(line, sizeof line, in) && sscanf(line, "%19s %99s %ld %ld %c", op, name, &off, &ln, &ch) == 5) {
		if (!strcmp(op, "sh")) { char cmd[2000]; if (!fgets(cmd, sizeof cmd, in)) break; int x = system(cmd); if (x) dprintf(s, "error exit %d\n", x); else dprintf(s, "ok\n"); continue; }
		int f = open(name, O_RDWR | O_CREAT | (!strcmp(op, "add") ? O_APPEND : 0), 0666), r = f < 0; memset(b, ch, ln);
		if (!r) {
			if (!strcmp(op, "write")) r = pwrite(f, b, ln, off) != ln;
			else if (!strcmp(op, "add")) r = write(f, b, ln) != ln;
			else if (!strcmp(op, "end")) { lseek(f, 0, SEEK_END); r = write(f, b, ln) != ln; }
			else if (!strcmp(op, "lockend")) { r = lock(f, F_WRLCK); lseek(f, 0, SEEK_END); r |= write(f, b, ln) != ln; r |= lock(f, F_UNLCK); }
			else if (!strcmp(op, "read")) r = pread(f, b, sizeof b, 0) < 0;
			int e = errno; if (close(f)) r = 1; else errno = e;
		}
		if (r) dprintf(s, "error %s\n", strerror(errno)); else dprintf(s, "ok\n");
	}
	return 0;
}
