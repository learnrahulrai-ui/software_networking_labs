// veth_order.cpp : the veth lost wake-up, measured on x86-64. No kernel, no root.
// build: g++ -std=c++17 -O2 -g -Wall -pthread veth_order.cpp -o veth_order
// run  : ./veth_order            1000000 rounds x 3 runs
// Boilerplate is done. TODO 1, 2, 3 are yours. It compiles before you fill them.
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <emmintrin.h>
#include <pthread.h>
#include <sched.h>
#include <thread>

// mark at +0, signal at +128, go at +256, done at +384. 128/64 = 2 cache lines apart.
struct Shared {
    alignas(128) volatile int mark;      // 1 = "receiver was told", 0 = "tell the receiver"
    alignas(128) volatile int signal;    // 1 = "receiver thread, run now"
    alignas(128) std::atomic<long> go;   // round number: 1, 2, 3, ... 1000000
    alignas(128) std::atomic<int> done;  // 0 -> 1 -> 2, 2 = both threads finished the round
};
static Shared s;

enum Run { TWO_NORMAL_WRITES = 0, WEAK_FIRST_WRITE = 1, WEAK_FIRST_WRITE_PLUS_TODO1 = 2 };

// ---------------------------------------------------------------- TODO 1
// Called between "mark = 1" and "signal = 1" in run 3 only.
// Now:    empty -> mark can land after signal -> run 3 stuck > 0
// Wanted: mark lands first, every round       -> run 3 stuck = 0 of 1000000
// One line. emmintrin.h holds three candidates: _mm_lfence, _mm_sfence, _mm_pause.
static inline void todo1_between_the_two_writes() {
}

// ---------------------------------------------------------------- TODO 2
// Called when both threads finished, so no write is still on its way.
// (mark, receiver_idle) = (0,1) (1,1) (0,0) (1,0) -> 4 rows, 1 row is stuck. Which one?
static bool todo2_is_stuck(int mark, int receiver_idle) {
    (void)mark; (void)receiver_idle;
    return false;
}

// ---------------------------------------------------------------- TODO 3
// Ring = 256 slots. Stuck with `in_ring` packets waiting, 1 packet arrives per call,
// receiver takes 0. Return how many more packets fit before the first one has no slot.
// in_ring = 0 -> ?   in_ring = 255 -> ?   in_ring = 256 -> ?
static int todo3_packets_that_still_fit(int in_ring) {
    (void)in_ring;
    return -1;
}

// ================================================================ boilerplate
static void pin(int cpu) {
    cpu_set_t set; CPU_ZERO(&set); CPU_SET(cpu, &set);
    pthread_setaffinity_np(pthread_self(), sizeof set, &set);
}

static void wait_round(long i) {
    while (s.go.load(std::memory_order_acquire) != i) _mm_pause();
}

static void sender(Run run, long rounds, int cpu) {
    pin(cpu);
    for (long i = 1; i <= rounds; i++) {
        wait_round(i);
        if (run == TWO_NORMAL_WRITES) s.mark = 1;                // mov    : lands in order
        else _mm_stream_si32(const_cast<int *>(&s.mark), 1);     // movnti : may land late
        if (run == WEAK_FIRST_WRITE_PLUS_TODO1) todo1_between_the_two_writes();
        __asm__ volatile("" ::: "memory");                       // stops the compiler only
        s.signal = 1;
        s.done.fetch_add(1);                                     // everything has landed here
    }
}

static void receiver(long rounds, int cpu, long *signal_first) {
    pin(cpu);
    for (long i = 1; i <= rounds; i++) {
        wait_round(i);
        while (!s.signal) { }                                    // awake, reading its bit
        if (s.mark == 0) ++*signal_first;                        // signal landed, mark has not
        s.mark = 0;                                              // end of poll
        _mm_mfence();
        s.done.fetch_add(1);                                     // idle from here on
    }
}

int main(int argc, char **argv) {
    const long rounds = argc > 1 ? std::atol(argv[1]) : 1000000;
    const int cpus = static_cast<int>(std::thread::hardware_concurrency());
    if (cpus < 3) { std::puts("needs 3 processors"); return 1; }
    const char *name[] = {"1: mov, mov", "2: movnti, mov", "3: movnti, TODO 1, mov"};
    long stuck[3] = {0, 0, 0};
    pin(1);
    for (int r = 0; r < 3; r++) {
        long signal_first = 0;
        s.go = 0;
        std::thread a(sender, static_cast<Run>(r), rounds, 0), b(receiver, rounds, 2, &signal_first);
        for (long i = 1; i <= rounds; i++) {
            s.mark = 0; s.signal = 0; s.done = 0;
            s.go.store(i);
            while (s.done.load() != 2) _mm_pause();
            if (todo2_is_stuck(s.mark, 1)) stuck[r]++;
        }
        a.join(); b.join();
        std::printf("run %-24s rounds=%ld signal_first=%ld stuck=%ld\n", name[r], rounds, signal_first, stuck[r]);
    }
    const bool t2 = todo2_is_stuck(1, 1) != todo2_is_stuck(0, 1);
    const bool t3 = todo3_packets_that_still_fit(0) + todo3_packets_that_still_fit(255) + todo3_packets_that_still_fit(256) == 257;
    std::printf("TODO 1 %s\nTODO 2 %s\nTODO 3 %s\n",
                !t2 ? "fill TODO 2 first" : stuck[1] == 0 ? "no late write seen, run again" : stuck[2] == 0 ? "ok" : "still stuck",
                t2 ? "ok" : "not filled", t3 ? "ok" : "not filled");
}
