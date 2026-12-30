// NOT YET RUN ON ARM. Written on x86, where the late write can't happen.
// veth_order_arm.cpp : the veth lost wake-up with ordinary writes. Android phone or any Linux. root = 0.
// phone : Termux app -> pkg install clang
// build : clang++ -std=c++17 -O2 -g -pthread veth_order_arm.cpp -o veth_order_arm     (g++ works too)
// run   : ./veth_order_arm            every pair of processors, 200 batches x 1024 rounds each
//
// one round = the 2 writes of veth, then 1 receiver poll
//   sender   : mark = 1              str                 WRITE_ONCE(rq->rx_notify_masked, true)
//              signal |= 1           ldset or ldxr/stxr  set_bit(NAPI_STATE_SCHED_THREADED), no order
//   receiver : waits for signal = 1, reads mark, writes mark = 0
//   end      : both threads meet at a full barrier -> mark = 1 -> stuck
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <sched.h>
#include <thread>
#include <unistd.h>

constexpr int ROUNDS = 1024;                             // 1024 x 128 bytes = 131072 bytes per array
struct alignas(128) Cell { std::atomic<int> v; };
static Cell mark_[ROUNDS], signal_[ROUNDS];

// ---------------------------------------------------------------- TODO 1
// Runs between the 2 writes in the second table only.
// Now:    empty -> second table = same as first
// Wanted: stuck = 0 on every pair
// One line. The kernel's smp_wmb() on ARM64 is: __asm__ volatile("dmb ishst" ::: "memory");
// First try it on the line BEFORE mark = 1 (place P), then here (place Q). Write both counts down.
static inline void todo1_between_the_two_writes() {
}

// ================================================================ boilerplate
static bool pin(int cpu) {
    cpu_set_t set; CPU_ZERO(&set); CPU_SET(cpu, &set);
    return sched_setaffinity(0, sizeof set, &set) == 0;
}

static std::atomic<long> phase[2];
static void meet_other(int me, long n) {                 // full barrier on both sides
    phase[me].store(n, std::memory_order_seq_cst);
    std::atomic_thread_fence(std::memory_order_seq_cst);
    while (phase[1 - me].load(std::memory_order_seq_cst) < n) { }
    std::atomic_thread_fence(std::memory_order_seq_cst);
}

struct Count { long signal_first = 0, stuck = 0; bool pinned = true; };

static Count run_pair(int cpu_a, int cpu_b, int batches, bool with_todo) {
    Count c; bool pa = true, pb = true;
    phase[0] = 0; phase[1] = 0;
    std::thread a([&] {
        pa = pin(cpu_a); long n = 0;
        for (int b = 0; b < batches; b++) {
            for (auto &s : signal_) s.v.store(0, std::memory_order_relaxed);   // A owns 1024 signal lines
            meet_other(0, ++n);                                                // B owns 1024 mark lines
            for (int k = 0; k < ROUNDS; k++) {
                mark_[k].v.store(1, std::memory_order_relaxed);                // line is far: may land late
                if (with_todo) todo1_between_the_two_writes();
                signal_[k].v.fetch_or(1, std::memory_order_relaxed);           // line is near: lands early
            }
            meet_other(0, ++n);
            for (auto &m : mark_) c.stuck += m.v.load(std::memory_order_relaxed);
            meet_other(0, ++n);
        }
    });
    std::thread r([&] {
        pb = pin(cpu_b); long n = 0;
        for (int b = 0; b < batches; b++) {
            for (auto &m : mark_) m.v.store(0, std::memory_order_relaxed);
            meet_other(1, ++n);
            for (int k = 0; k < ROUNDS; k++) {
                while (!signal_[k].v.load(std::memory_order_relaxed)) { }
                if (!mark_[k].v.load(std::memory_order_relaxed)) c.signal_first++;
                mark_[k].v.store(0, std::memory_order_relaxed);                // end of poll
            }
            meet_other(1, ++n);
            meet_other(1, ++n);
        }
    });
    a.join(); r.join();
    c.pinned = pa && pb;
    return c;
}

int main(int argc, char **argv) {
    const int batches = argc > 1 ? std::atoi(argv[1]) : 200;
    const int cpus = static_cast<int>(sysconf(_SC_NPROCESSORS_CONF));
#if defined(__aarch64__)
    std::puts("processor type: ARM64");
#elif defined(__x86_64__)
    std::puts("processor type: x86-64, 2 ordinary writes land in order, stuck = 0 expected");
#endif
    std::printf("processors = %d, rounds per pair = %d x %d = %d\n", cpus, batches, ROUNDS, batches * ROUNDS);
    for (int table = 0; table < 2; table++) {
        std::printf("\n%s\nsender receiver signal_first stuck\n", table ? "table 2: mark, TODO 1, signal" : "table 1: mark, signal");
        long total = 0, stuck = 0;
        for (int a = 0; a < cpus; a++)
            for (int b = 0; b < cpus; b++) {
                if (a == b) continue;
                Count c = run_pair(a, b, batches, table == 1);
                if (!c.pinned) continue;                                       // processor offline or not allowed
                total += static_cast<long>(batches) * ROUNDS; stuck += c.stuck;
                std::printf("%6d %8d %12ld %5ld\n", a, b, c.signal_first, c.stuck);
            }
        std::printf("total stuck = %ld of %ld\n", stuck, total);
    }
}
