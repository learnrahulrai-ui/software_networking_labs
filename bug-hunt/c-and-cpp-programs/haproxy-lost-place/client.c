/* usage: client <port> <clients> <max seconds> <max random pause in microseconds>
 * Each client sends GET / on its own connection, waits for the answer, pauses for a random time, and repeats.
 * Stops when no client got an answer for 3 seconds, and says after how many requests that was. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <pthread.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
static int port, pause_us; static volatile long done; static volatile int quit;
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static void *run(void *arg)
{
	unsigned seed = (long)arg * 7919 + time(0); char b[4096]; int one = 1, fd = -1;
	const char *req = "GET / HTTP/1.1\r\nHost: x\r\n\r\n";
	struct sockaddr_in a = { .sin_family = AF_INET, .sin_port = htons(port), .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
	while (!quit) {
		if (fd < 0) {
			fd = socket(AF_INET, SOCK_STREAM, 0); setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
			if (connect(fd, (void *)&a, sizeof(a)) < 0) { close(fd); fd = -1; usleep(1000); continue; }
		}
		if (write(fd, req, strlen(req)) < 0) { close(fd); fd = -1; continue; }
		int n = read(fd, b, sizeof(b) - 1);
		if (n <= 0) { close(fd); fd = -1; continue; }
		__sync_fetch_and_add(&done, 1);
		if (pause_us) { double e = now() + (rand_r(&seed) % pause_us) / 1e6; while (now() < e) ; }
	}
	return 0;
}
int main(int c, char **v)
{
	int n = atoi(v[2]), max = atoi(v[3]); port = atoi(v[1]); pause_us = atoi(v[4]);
	pthread_t t; for (long i = 0; i < n; i++) pthread_create(&t, 0, run, (void *)i);
	double start = now(), last = start; long seen = 0;
	while (now() - start < max) {
		usleep(100000);
		if (done != seen) { seen = done; last = now(); }
		else if (now() - last > 3) { printf("  no answer any more after %ld requests, %.1f seconds\n", seen, last - start); return 1; }
	}
	printf("  still running after %ld requests, %d seconds\n", seen, max); return 0;
}
