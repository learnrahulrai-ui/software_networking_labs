// hog MB [thread]: touch MB of memory, then sleep. With "thread", the main thread exits and a worker does the work.
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <signal.h>
static size_t mb; static int waitsig;
static void *work(void *a) {
	if (waitsig) { sigset_t s; int x; sigemptyset(&s); sigaddset(&s, SIGUSR1); sigwait(&s, &x); }
	char *p = malloc(mb << 20);
	for (size_t i = 0; i < mb << 20; i += 4096) p[i] = 1;
	printf("hog %d touched %zu MB\n", getpid(), mb); fflush(stdout);
	for (;;) pause();
}
int main(int c, char **v) {
	pthread_t t; int thr = 0;
	mb = atoi(v[1]);
	for (int i = 2; i < c; i++) { if (!strcmp(v[i], "thread")) thr = 1; if (!strcmp(v[i], "wait")) waitsig = 1; }
	sigset_t s; sigemptyset(&s); sigaddset(&s, SIGUSR1); sigprocmask(SIG_BLOCK, &s, 0);
	if (!thr) work(0);
	pthread_create(&t, 0, work, 0);
	pthread_exit(0);
}
