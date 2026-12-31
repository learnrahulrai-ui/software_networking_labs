// a server that needs 20 ms for every write, like a busy disk
#define _GNU_SOURCE
#include <dlfcn.h>
#include <sys/types.h>
#include <unistd.h>
ssize_t pwrite(int f, const void *b, size_t n, off_t o) { static ssize_t (*r)(int, const void *, size_t, off_t); if (!r) r = dlsym(RTLD_NEXT, "pwrite64"); if (n >= 4096) usleep(20000); return r(f, b, n, o); }
ssize_t pwrite64(int f, const void *b, size_t n, off_t o) { return pwrite(f, b, n, o); }
