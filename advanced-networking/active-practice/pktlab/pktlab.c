// SPDX-License-Identifier: GPL-2.0-only
/* Edit TODO 01..10 only. The test harness and device plumbing follow. */
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/netdevice.h>
#include <linux/etherdevice.h>
#include <linux/skbuff.h>
#include <linux/ip.h>
#include <linux/udp.h>
#include <linux/slab.h>
#include <linux/spinlock.h>
#include <linux/workqueue.h>
#include <linux/ktime.h>
#include <linux/jiffies.h>
#include <net/net_namespace.h>
#include <net/ip.h>

#define CAP 4U  /* four jobs: indices 0,1,2,3 */
#define NF 2U   /* two distinct flow entries; third tests exhaustion */
#define IDLE_MS 1000ULL
struct flow_key { __be32 src, dst; __be16 sport, dport; u8 proto; };
struct flow { bool used; struct flow_key key; u64 packets, bytes, first, last; };
struct totals { u64 packets, bytes; };
struct job { struct sk_buff *tx, *obs; u32 len, id; u64 seen_ms; bool completed; };
struct fifo { struct job slot[CAP]; unsigned int head, tail, count; };

/* Two metadata objects, one data area. On allocation failure return NULL.
 * Contract: caller retains its original skb; clone must be separately releasable.
 * xmit cannot sleep. Linux API: skb_clone(skb, gfp_t flags). */
static struct sk_buff *observe(struct sk_buff *skb)
{
    /* TODO 01: create a shared-data observer reference. */
    return NULL;
}

/* Caller holds queue lock. Success transfers both pointers into queue.
 * Full: no changes, caller retains both. head=3, tail=3, count=0 -> fill 4 -> reject 5th. */
static bool put_job(struct fifo *q, const struct job *j)
{
    /* TODO 02: bounded admission and producer position. */
    return false;
}

/* Caller holds queue lock. Success transfers one job out, clears old slot.
 * Empty: no changes to output or queue. All four slots must become reusable. */
static bool take_job(struct fifo *q, struct job *out)
{
    /* TODO 03: oldest job, ownership transfer, consumer position. */
    return false;
}

/* Extract directional IPv4/UDP key and IP total length from an Ethernet skb.
 * This lab accepts untagged Ethernet, IPv4 (IHL 5..15), unfragmented UDP only.
 * Use skb_header_pointer(skb, byte_offset, sizeof object, &local_object).
 * On failure leave both outputs untouched. Reject short/inconsistent lengths,
 * wrong EtherType/version/protocol, fragments (MF or nonzero fragment offset).
 * Ethernet=14, IPv4 header=IHL*4, UDP=8; IPv4 total length includes IPv4 header.
 * skb_header_pointer can return NULL; network byte order uses ntohs(). */
static bool decode(const struct sk_buff *skb, struct flow_key *out, u32 *ip_bytes)
{
    /* TODO 04: validate then extract the five fields. */
    return false;
}

/* Network-order fields: compare values, not padding or pointer identity. */
static bool key_equal(const struct flow_key *a, const struct flow_key *b)
{
    /* TODO 05: compare the complete directional key. */
    return false;
}

/* Existing key wins even if an earlier slot is empty. If absent, initialise
 * a free slot with key, used=true, zero counts. No eviction; full => NULL. */
static struct flow *select_flow(struct flow tab[NF], const struct flow_key *key)
{
    /* TODO 06: find existing or claim one unused entry. */
    return NULL;
}

/* First packet establishes first/last; next packet extends counts and time.
 * Clock supplied in milliseconds, monotonic in this lab. bytes = IP total length. */
static void account(struct flow *f, u32 bytes, u64 now)
{
    /* TODO 07: preserve first time, update last time and both counters. */
}

/* A completed job can be counted only once. j->len is Ethernet skb length.
 * This function does not free anything. Repeated completion returns false. */
static bool finish_tx(struct job *j, struct totals *t)
{
    /* TODO 08: completion transition + exactly-once totals. */
    return false;
}

/* Caller owns a reference or NULL. On return pointer must be NULL.
 * API: consume_skb(skb) releases one owned reference. Never free skb->data. */
static void release_ref(struct sk_buff **ref)
{
    /* TODO 09: release the reference once, leave an empty slot. */
}

/* Idle timeout: now>=last and elapsed>=idle. Do not expire unused entries.
 * Success: copy full record into out, clear live slot so it can be reused.
 * Failure: leave slot and output untouched. No subtraction underflow. */
static bool expire_one(struct flow *f, u64 now, u64 idle, struct flow *out)
{
    /* TODO 10: expiry boundary, snapshot before clearing. */
    return false;
}

/* ---------- TEST AND DEVICE PLUMBING: supplied, do not edit ---------- */
static bool live;
module_param(live, bool, 0444);
static unsigned int passed, failed;
static void check(const char *name, bool ok)
{
    pr_info("pktlab TEST %s %s\n", name, ok ? "PASS" : "FAIL");
    if (ok) passed++; else failed++;
}

/* Fixed TEST-NET addresses; not observed browser endpoints. */
static const struct flow_key ka = { .src = cpu_to_be32(0xc000020a), .dst = cpu_to_be32(0xc6336414),
    .sport = cpu_to_be16(53000), .dport = cpu_to_be16(443), .proto = IPPROTO_UDP };
static const struct flow_key kb = { .src = cpu_to_be32(0xc000020a), .dst = cpu_to_be32(0xc6336414),
    .sport = cpu_to_be16(53001), .dport = cpu_to_be16(443), .proto = IPPROTO_UDP };

static bool fields_match(const struct flow_key *a, const struct flow_key *b)
{
    return a->src == b->src && a->dst == b->dst && a->sport == b->sport &&
           a->dport == b->dport && a->proto == b->proto;
}

/* Real kernel skb allocation; test fixture bytes are generated, not captured. */
static struct sk_buff *fixture(unsigned int len, const struct flow_key *k)
{
    struct sk_buff *s;
    struct ethhdr eth = { .h_proto = htons(ETH_P_IP) };
    struct iphdr ip = { .version = 4, .ihl = 5, .ttl = 64, .protocol = IPPROTO_UDP };
    struct udphdr udp = { .source = k->sport, .dest = k->dport };
    if (len < ETH_HLEN + sizeof(ip) + sizeof(udp)) return NULL;
    s = alloc_skb(len, GFP_KERNEL);
    if (!s) return NULL;
    memset(eth.h_dest, 0x02, ETH_ALEN);
    memset(eth.h_source, 0x04, ETH_ALEN);
    ip.saddr = k->src; ip.daddr = k->dst;
    ip.tot_len = htons(len - ETH_HLEN);
    ip_send_check(&ip);
    udp.len = htons(len - ETH_HLEN - sizeof(ip));
    memset(skb_put(s, len), 0xa5, len);
    memcpy(s->data, &eth, sizeof(eth));
    memcpy(s->data + ETH_HLEN, &ip, sizeof(ip));
    memcpy(s->data + ETH_HLEN + sizeof(ip), &udp, sizeof(udp));
    s->protocol = htons(ETH_P_IP);
    skb_reset_mac_header(s);
    skb_set_network_header(s, ETH_HLEN);
    return s;
}

static void test01(void)
{
    struct sk_buff *s = fixture(900, &ka), *c;
    bool ok;
    if (!s) { check("01 allocation", false); return; }
    c = observe(s);
    ok = c && c != s && c->data == s->data && c->len == 900;
    check("01 distinct metadata shared data", ok);
    if (c && c != s) {
        consume_skb(s);
        check("01 observer survives tx release", c->len == 900 && c->data[899] == 0xa5);
        consume_skb(c);
    } else {
        if (c == s && refcount_read(&s->users) > 1) consume_skb(c);
        consume_skb(s); check("01 observer survives tx release", false);
    }
}

static void test02_03(void)
{
    struct fifo q = { .head = 3, .tail = 3 };
    struct job j = {}, out = { .id = 99 };
    unsigned int i;
    bool ok = true, a;
    for (i = 1; i <= CAP; i++) { j.id = i; a = put_job(&q, &j); ok &= a; }
    check("02 accept four wrap", ok && q.count == CAP && q.tail == 3 && q.head == 3 &&
          q.slot[3].id == 1 && q.slot[0].id == 2 && q.slot[1].id == 3 && q.slot[2].id == 4);
    j.id = 5; a = put_job(&q, &j);
    check("02 reject fifth unchanged", !a && q.count == CAP && q.head == 3 && q.tail == 3 &&
          q.slot[3].id == 1 && q.slot[0].id == 2 && q.slot[1].id == 3 && q.slot[2].id == 4);
    /* Test dequeue independently, even if TODO 02 is missing. */
    memset(&q, 0, sizeof(q)); q.head = q.tail = 3; q.count = CAP;
    for (i = 0; i < CAP; i++) q.slot[(3+i)%CAP].id = i+1;
    ok = true;
    for (i = 1; i <= CAP; i++) {
        a = take_job(&q, &out); ok &= a && out.id == i;
    }
    check("03 FIFO wrap and cleared slots", ok && q.count == 0 && q.head == 3 &&
          !q.slot[0].id && !q.slot[1].id && !q.slot[2].id && !q.slot[3].id);
    out.id = 99; a = take_job(&q, &out);
    check("03 empty unchanged", !a && out.id == 99 && q.count == 0);
}

static void test04(void)
{
    struct sk_buff *s = fixture(900, &ka);
    struct flow_key out = {};
    u32 len = 0;
    bool a;
    if (!s) { check("04 allocation", false); return; }
    a = decode(s, &out, &len);
    check("04 valid frame", a && fields_match(&out, &ka) && len == 886);
    /* Replace IPv4 version/IHL: 0x45 -> 0x44, header too short. */
    s->data[ETH_HLEN] = 0x44; out = kb; len = 77;
    a = decode(s, &out, &len);
    check("04 invalid IHL leaves outputs", !a && fields_match(&out, &kb) && len == 77);
    s->data[ETH_HLEN] = 0x45;
    s->data[ETH_HLEN + 6] = 0x20; /* MF flag */
    a = decode(s, &out, &len);
    check("04 fragment rejected", !a);
    s->data[ETH_HLEN + 6] = 0;
    s->data[ETH_HLEN + 9] = IPPROTO_TCP;
    a = decode(s, &out, &len); check("04 wrong protocol rejected", !a);
    s->data[ETH_HLEN + 9] = IPPROTO_UDP;
    s->data[12] = 0x86; s->data[13] = 0xdd;
    a = decode(s, &out, &len); check("04 wrong EtherType rejected", !a);
    s->data[12] = 0x08; s->data[13] = 0;
    s->data[ETH_HLEN+2] = 0xff; s->data[ETH_HLEN+3] = 0xff;
    a = decode(s, &out, &len); check("04 IP length exceeds skb", !a);
    s->data[ETH_HLEN+2] = 0x03; s->data[ETH_HLEN+3] = 0x76;
    s->data[ETH_HLEN+20+4] = 0xff; s->data[ETH_HLEN+20+5] = 0xff;
    a = decode(s, &out, &len); check("04 UDP length exceeds IP", !a);
    skb_trim(s, 41); a = decode(s, &out, &len);
    check("04 truncated UDP rejected", !a);
    consume_skb(s);
}

static void test05_06(void)
{
    struct flow_key other = ka;
    struct flow tab[NF] = {};
    struct flow *f;
    bool ok;
    check("05 equal key", key_equal(&ka, &ka));
    ok = !key_equal(&ka, &kb);
    other.dst = htonl(0xc6336415); ok &= !key_equal(&ka, &other);
    other = ka; other.src = htonl(0xc000020b); ok &= !key_equal(&ka, &other);
    other = ka; other.dport = htons(444); ok &= !key_equal(&ka, &other);
    other = ka; other.proto = IPPROTO_TCP; ok &= !key_equal(&ka, &other);
    check("05 all five fields matter", ok);
    tab[1].used = true; tab[1].key = ka; tab[1].packets = 7;
    f = select_flow(tab, &ka);
    check("06 existing after empty slot", f == &tab[1] && !tab[0].used && tab[1].packets == 7);
    f = select_flow(tab, &kb);
    check("06 create", f == &tab[0] && tab[0].used && fields_match(&tab[0].key, &kb) && !tab[0].packets && !tab[0].bytes);
    other = kb; other.sport = htons(53002);
    f = select_flow(tab, &other);
    check("06 capacity", !f && tab[0].used && tab[1].used);
}

static void test07_08(void)
{
    struct flow f = { .used = true, .key = ka };
    struct totals t = { .packets = 1296059, .bytes = 861512941 };
    struct job j = { .len = 900 }, k = { .len = 100 };
    struct flow zero = { .used = true, .key = kb };
    bool a,b,c;
    account(&f, 886, 10); account(&f, 286, 30);
    check("07 first last and totals", f.packets == 2 && f.bytes == 1172 && f.first == 10 && f.last == 30);
    account(&zero, 86, 0); account(&zero, 186, 40);
    check("07 zero is valid first timestamp", zero.packets == 2 && zero.bytes == 272 && zero.first == 0 && zero.last == 40);
    a = finish_tx(&j, &t); b = finish_tx(&j, &t); c = finish_tx(&k, &t);
    check("08 duplicate completion", a && !b && c && j.completed && k.completed && t.packets == 1296061 && t.bytes == 861513941);
}

static void test09(void)
{
    struct sk_buff *s = fixture(100, &ka), *c, *gs, *gc;
    bool ok;
    if (!s) { check("09 allocation", false); return; }
    c = skb_clone(s, GFP_KERNEL); /* fixture uses known-good API, not TODO 01 */
    if (!c) { consume_skb(s); check("09 allocation", false); return; }
    /* Guard references allow tests to distinguish clearing a pointer from
     * consuming its reference. The guard is test-only, never part of live TX. */
    gs = skb_get(s); gc = skb_get(c);
    release_ref(&s);
    ok = !s && refcount_read(&gs->users) == 1 && c->data[99] == 0xa5;
    if (!s) release_ref(&s);
    check("09 release original twice observer alive", ok && !s);
    release_ref(&c);
    check("09 release observer", !c && refcount_read(&gc->users) == 1);
    /* Reclaim both references on an untouched stub or clear-only attempt. */
    if (refcount_read(&gs->users) == 2) consume_skb(gs);
    if (refcount_read(&gc->users) == 2) consume_skb(gc);
    consume_skb(gs); consume_skb(gc);
}

static void test10(void)
{
    struct flow f = { .used = true, .key = ka, .packets = 2, .bytes = 1172, .first = 10, .last = 30 };
    struct flow out = { .packets = 99 };
    bool a;
    a = expire_one(&f, 29, 1000, &out);
    check("10 clock before last", !a && f.used && out.packets == 99);
    a = expire_one(&f, 1029, 1000, &out);
    check("10 one ms early", !a && f.used && out.packets == 99);
    a = expire_one(&f, 1030, 1000, &out);
    check("10 exact expiry snapshot", a && !f.used && out.used && out.packets == 2 && out.bytes == 1172 && out.first == 10 && out.last == 30 && fields_match(&out.key, &ka));
    a = expire_one(&f, 1031, 1000, &out);
    check("10 no duplicate export", !a);
}

static void run_tests(void)
{
    pr_info("pktlab BEGIN\n");
    test01(); test02_03(); test04(); test05_06(); test07_08(); test09(); test10();
    pr_info("pktlab RESULT passed=%u failed=%u\n", passed, failed);
}

struct lab_priv {
    spinlock_t lock;  /* queue + running + totals; worker owns flow table */
    struct fifo q;
    struct totals total;
    u64 drops, obs_drops;
    u32 next_id;
    bool running;
    struct delayed_work work;
    struct flow tab[NF];
};
static struct net_device *lab_dev;

static u64 now_ms(void) { return div_u64(ktime_get_boottime_ns(), NSEC_PER_MSEC); }
static void print_flow(const struct flow *f)
{
    pr_info("pktlab EXPORT src=%pI4:%u dst=%pI4:%u proto=%u packets=%llu ip_bytes=%llu first_ms=%llu last_ms=%llu\n",
        &f->key.src, ntohs(f->key.sport), &f->key.dst, ntohs(f->key.dport), f->key.proto,
        f->packets, f->bytes, f->first, f->last);
}
static void process_job(struct lab_priv *p, struct job *j)
{
    struct flow_key key;
    struct flow *f;
    unsigned long flags;
    u32 bytes;
    bool same = j->obs && j->tx && j->obs->data == j->tx->data;
    spin_lock_irqsave(&p->lock, flags);
    finish_tx(j, &p->total);
    spin_unlock_irqrestore(&p->lock, flags);
    /* Software completion: deliberately release TX before observer reads. */
    release_ref(&j->tx);
    pr_info("pktlab COMPLETE id=%u len=%u shared=%u observer_alive=%u\n", j->id, j->len, same, !!j->obs);
    if (j->obs && decode(j->obs, &key, &bytes)) {
        f = select_flow(p->tab, &key);
        if (f) account(f, bytes, j->seen_ms);
        else pr_info("pktlab FLOW_FULL id=%u\n", j->id);
    }
    release_ref(&j->obs);
}
static void lab_work(struct work_struct *w)
{
    struct lab_priv *p = container_of(to_delayed_work(w), struct lab_priv, work);
    struct job j;
    struct flow out;
    unsigned long flags;
    unsigned int i;
    /* bounded batch, even if producer never stops */
    for (i = 0; i < CAP; i++) {
        bool have;
        spin_lock_irqsave(&p->lock, flags);
        have = p->running && take_job(&p->q, &j);
        spin_unlock_irqrestore(&p->lock, flags);
        if (!have) break;
        process_job(p, &j);
    }
    for (i = 0; i < NF; i++)
        if (expire_one(&p->tab[i], now_ms(), IDLE_MS, &out)) print_flow(&out);
    spin_lock_irqsave(&p->lock, flags);
    if (p->running) schedule_delayed_work(&p->work, msecs_to_jiffies(30));
    spin_unlock_irqrestore(&p->lock, flags);
}
static netdev_tx_t lab_xmit(struct sk_buff *skb, struct net_device *dev)
{
    struct lab_priv *p = netdev_priv(dev);
    struct job j = { .tx = skb, .len = skb->len };
    unsigned long flags;
    bool accepted;
    j.obs = observe(skb);
    spin_lock_irqsave(&p->lock, flags);
    j.id = ++p->next_id;
    j.seen_ms = now_ms();
    if (!j.obs) p->obs_drops++;
    accepted = p->running && put_job(&p->q, &j);
    if (!accepted) p->drops++;
    spin_unlock_irqrestore(&p->lock, flags);
    if (!accepted) { if (j.obs) dev_consume_skb_any(j.obs); dev_consume_skb_any(skb); }
    /* Sink deliberately drops on full; NETDEV_TX_OK consumes skb in both cases. */
    return NETDEV_TX_OK;
}
static int lab_open(struct net_device *dev)
{
    struct lab_priv *p = netdev_priv(dev);
    unsigned long flags;
    if (net_eq(dev_net(dev), &init_net)) return -EPERM;
    spin_lock_irqsave(&p->lock, flags);
    p->running = true;
    schedule_delayed_work(&p->work, msecs_to_jiffies(30));
    spin_unlock_irqrestore(&p->lock, flags);
    netif_start_queue(dev);
    return 0;
}
static int lab_stop(struct net_device *dev)
{
    struct lab_priv *p = netdev_priv(dev);
    unsigned long flags;
    unsigned int i;
    netif_tx_disable(dev);
    spin_lock_irqsave(&p->lock, flags); p->running = false; spin_unlock_irqrestore(&p->lock, flags);
    cancel_delayed_work_sync(&p->work);
    /* No producers/worker remain. Abort queued packets, independently of TODOs. */
    for (i = 0; i < CAP; i++) {
        struct job *j = &p->q.slot[i];
        if (j->obs) consume_skb(j->obs);
        if (j->tx) { consume_skb(j->tx); spin_lock_irqsave(&p->lock, flags); p->drops++; spin_unlock_irqrestore(&p->lock, flags); }
    }
    memset(&p->q, 0, sizeof(p->q));
    for (i = 0; i < NF; i++) if (p->tab[i].used && p->tab[i].packets) print_flow(&p->tab[i]);
    memset(p->tab, 0, sizeof(p->tab));
    return 0;
}
static void lab_stats(struct net_device *dev, struct rtnl_link_stats64 *s)
{
    struct lab_priv *p = netdev_priv(dev);
    unsigned long flags;
    spin_lock_irqsave(&p->lock, flags);
    s->tx_packets = p->total.packets; s->tx_bytes = p->total.bytes; s->tx_dropped = p->drops;
    spin_unlock_irqrestore(&p->lock, flags);
}
static const struct net_device_ops lab_ops = {
    .ndo_open = lab_open, .ndo_stop = lab_stop, .ndo_start_xmit = lab_xmit,
    .ndo_get_stats64 = lab_stats,
};
static void lab_setup(struct net_device *dev)
{
    ether_setup(dev);
    dev->netdev_ops = &lab_ops;
    dev->flags |= IFF_NOARP;
    dev->flags &= ~IFF_MULTICAST;
    eth_hw_addr_random(dev);
}
static int __init pktlab_init(void)
{
    struct lab_priv *p;
    int err;
    run_tests();
    if (!live) return 0;
    if (failed) return -EINVAL;
    lab_dev = alloc_netdev(sizeof(*p), "pktlab0", NET_NAME_USER, lab_setup);
    if (!lab_dev) return -ENOMEM;
    p = netdev_priv(lab_dev);
    spin_lock_init(&p->lock);
    INIT_DELAYED_WORK(&p->work, lab_work);
    err = register_netdev(lab_dev);
    if (err) { free_netdev(lab_dev); lab_dev = NULL; return err; }
    return 0;
}
static void __exit pktlab_exit(void)
{
    if (lab_dev) { unregister_netdev(lab_dev); free_netdev(lab_dev); }
}
module_init(pktlab_init);
module_exit(pktlab_exit);
MODULE_LICENSE("GPL");
MODULE_AUTHOR("user");
MODULE_DESCRIPTION("Isolated asynchronous packet ownership and flow accounting exercise");