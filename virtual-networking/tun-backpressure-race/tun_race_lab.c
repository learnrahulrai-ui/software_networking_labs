// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/errno.h>
#include <linux/types.h>

/*
 * Private deterministic model only. No net_device, no packet I/O, no threads,
 * no live driver changes. 0 = NULL; nonzero values = packet IDs, not pointers.
 * Tests are inputs, not solutions. Worksheet 1–76 maps to TODO 1–5.
 */
#define MAX_SLOTS 64
struct model {
    unsigned int size, batch, producer, head, tail, unread, cons_cnt;
    unsigned int slot[MAX_SLOTS];
    bool stopped, up, flag, qdisc, owner;
    unsigned int wake_calls;
    int checked_full, seen_space, seen_stopped;
};
enum event { CHECK_FULL, STOP_TX, CONSUME, READ_SPACE, READ_STOP,
             PRODUCER_WAKE, CONSUMER_WAKE, SET_DOWN, CLEAR_OWNER };
struct trial {
    const char *name;
    unsigned int size, batch, unread;
    bool stopped, flag, qdisc;
    const enum event *events;
    unsigned int count;
};

/* TODO 1: 4→1, 64→16; head/tail wrap, deferred clearing; worksheet 27–36.
 * Return 0 if a packet was consumed, -ENOENT if none, or -EOPNOTSUPP until filled.
 */
static int consume(struct model *m)
{
    (void)m;
    return -EOPNOTSUPP;
}

/* TODO 2: CHECK_FULL records predicate in checked_full; STOP_TX acts on saved
 * full observation (separate events model interleaving). Worksheet 43–46.
 * Actual Linux combines these within producer_lock; consumer can still run. */
static int producer_event(struct model *m, enum event e)
{
    (void)m;
    (void)e;
    return -EOPNOTSUPP;
}

/* TODO 3: record producer's observed slot state, consumer's observed stop state.
 * Worksheet 14–25: use paper for stale-read and barrier models. This serial
 * replay alone cannot reproduce weak-memory behavior or validate real barriers.
 */
static int observe(struct model *m, enum event e)
{
    (void)m;
    (void)e;
    return -EOPNOTSUPP;
}

/* TODO 4: producer recheck wake; worksheet 45–46; do not reset consumer credit. */
static int producer_wake(struct model *m)
{
    (void)m;
    return -EOPNOTSUPP;
}

/* TODO 5: consumer guards, credit, threshold/empty rule; worksheet 37–40,49–51.
 * A CONSUMER_WAKE event models a successful preceding CONSUME (one packet).
 */
static int consumer_wake(struct model *m)
{
    (void)m;
    return -EOPNOTSUPP;
}

static int apply(struct model *m, enum event e)
{
    switch (e) {
    case CHECK_FULL: case STOP_TX: return producer_event(m, e);
    case CONSUME: return consume(m);
    case READ_SPACE: case READ_STOP: return observe(m, e);
    case PRODUCER_WAKE: return producer_wake(m);
    case CONSUMER_WAKE: return consumer_wake(m);
    case SET_DOWN: m->up = false; return 0;
    case CLEAR_OWNER: m->owner = false; return 0;
    }
    return -EINVAL;
}

/* Test input schedules only. No answer table. */
static const enum event a[] = {CHECK_FULL, CONSUME, READ_STOP, CONSUMER_WAKE, STOP_TX};
static const enum event b[] = {CHECK_FULL, STOP_TX, CONSUME, READ_STOP, CONSUMER_WAKE, CONSUME, READ_STOP, CONSUMER_WAKE};
static const enum event c[] = {CHECK_FULL, CONSUME, READ_STOP, CONSUMER_WAKE, STOP_TX, READ_SPACE, PRODUCER_WAKE};
static const enum event d[] = {CONSUME, READ_STOP, CONSUMER_WAKE};
static const enum event e[] = {SET_DOWN, CONSUME, READ_STOP, CONSUMER_WAKE};
static const enum event f[] = {CLEAR_OWNER, CONSUME, READ_STOP, CONSUMER_WAKE};
#define ONE_READ CONSUME, READ_STOP, CONSUMER_WAKE
#define FOUR_READS ONE_READ, ONE_READ, ONE_READ, ONE_READ
static const enum event g[] = {FOUR_READS, FOUR_READS, FOUR_READS, FOUR_READS};
#undef FOUR_READS
#undef ONE_READ
#define TRIAL(n,s,b,u,st,fl,q,ev) {n,s,b,u,st,fl,q,ev,ARRAY_SIZE(ev)}
static const struct trial trials[] = {
    TRIAL("01_lost_wake_order",4,1,4,false,true,true,a),
    TRIAL("02_threshold",4,1,4,false,true,true,b),
    TRIAL("03_recheck",4,1,4,false,true,true,c),
    TRIAL("04_empty_override",5,1,1,true,true,true,d),
    TRIAL("05_shutdown_guard",4,1,4,true,true,true,e),
    TRIAL("06_owner_guard",4,1,4,true,true,true,f),
    TRIAL("07_batch_deferred",64,16,64,true,true,true,g),
};

static void trace(const char *name, unsigned int i, int event, int rc,
                  const struct model *m)
{
    unsigned int j, reusable = 0;
    /* Count actual zero slots, independently from unread count. */
    for (j = 0; j < m->size; j++)
        reusable += m->slot[j] == 0;
    pr_info("tun_race_lab %s i=%u event=%d rc=%d reusable=%u unread=%u stopped=%d head=%u tail=%u producer=%u cnt=%u wakes=%u checked_full=%d seen_space=%d seen_stopped=%d\n",
            name, i, event, rc, reusable, m->unread, m->stopped, m->head,
            m->tail, m->producer, m->cons_cnt, m->wake_calls, m->checked_full,
            m->seen_space, m->seen_stopped);
}

static void run_trial(const struct trial *t)
{
    struct model m = {0};
    unsigned int i;
    int rc;
    if (!t->size || t->size > MAX_SLOTS || t->unread > t->size)
        return;
    m.size = t->size; m.batch = t->batch; m.unread = t->unread;
    m.stopped = t->stopped; m.flag = t->flag; m.qdisc = t->qdisc;
    m.up = true; m.owner = true;
    m.checked_full = -1; m.seen_space = -1; m.seen_stopped = -1;
    for (i = 0; i < m.unread; i++)
        m.slot[i] = (i + 1) * 11;
    m.producer = m.unread % m.size;
    trace(t->name, 0, -1, 0, &m);
    for (i = 0; i < t->count; i++) {
        rc = apply(&m, t->events[i]);
        if (m.size != t->size || m.head >= m.size || m.tail >= m.size ||
            m.producer >= m.size || m.unread > m.size) {
            pr_err("tun_race_lab %s invalid state at event %u\n", t->name, i);
            return;
        }
        trace(t->name, i + 1, t->events[i], rc, &m);
        if (rc) {
            pr_info("tun_race_lab %s %s\n", t->name,
                    rc == -EOPNOTSUPP ? "TODO not implemented" : "event failed");
            return;
        }
    }
    pr_info("tun_race_lab %s trace complete; compare to worksheet\n", t->name);
}

static int __init tun_race_lab_init(void)
{
    unsigned int i;
    for (i = 0; i < ARRAY_SIZE(trials); i++)
        run_trial(&trials[i]);
    return 0;
}
static void __exit tun_race_lab_exit(void) { }
module_init(tun_race_lab_init);
module_exit(tun_race_lab_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Private TUN stop/wake worksheet model; no network operations");
