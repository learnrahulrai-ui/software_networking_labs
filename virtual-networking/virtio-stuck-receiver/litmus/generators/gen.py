#!/usr/bin/env python3
"""Write the kernel-memory-model (LKMM) tests for the threaded NAPI hand-off.

state: 0 idle, 1 SCHED, 3 SCHED|SCHED_THREADED (napi->state)
P0 = CPU taking the receive interrupt, P1 = awake NAPI kthread, P2 = host.
"""
import os,sys
out=sys.argv[1]; os.makedirs(out,exist_ok=True)

BAR={'none':'','wmb':'\t\tsmp_wmb();\n','mbatomic':'\t\tsmp_mb__before_atomic();\n'}

def w(name,desc,body):
    open(f'{out}/{name}.litmus','w').write(f'C {name}\n\n(*\n * {desc}\n *)\n\n{body}')

# ---- control: veth, as fixed by 3eebbf8fa99 --------------------------------
def veth(b):
    return '''{}

P0(atomic_t *state, int *masked)
{
	int r0;

	r0 = atomic_cmpxchg(state, 0, 1);
	if (r0 == 0) {
		WRITE_ONCE(*masked, 1);
%s		atomic_or(2, state);
	}
}

P1(atomic_t *state, int *masked)
{
	int r0;
	int r1;

	r0 = atomic_read(state);
	if (r0 == 3) {
		r1 = atomic_cmpxchg(state, 3, 0);
		smp_store_mb(*masked, 0);
	}
}

exists (1:r0=3 /\\ state=0 /\\ masked=1)
''' % BAR[b]

# ---- "flags" style rings: split without EVENT_IDX, packed without EVENT_IDX -
# Same code shape in virtio_ring.c: shadow tested, then shadow and flags written.
def flags(b, host, start_disable=True, rmb=False, acq=False):
    dis='''		r1 = READ_ONCE(*shadow);
		if (r1 == 0) {
			WRITE_ONCE(*shadow, 1);
			WRITE_ONCE(*flags, 1);
		}
'''
    s='''{
	used=1;
}

P0(atomic_t *state, int *shadow, int *flags)
{
	int r0;
	int r1;

	r0 = atomic_cmpxchg(state, 0, 1);	/* napi_schedule_prep() */
	if (r0 == 0) {
%s%s		atomic_or(2, state);		/* set_bit(SCHED_THREADED) */
	}
}

P1(atomic_t *state, int *shadow, int *flags%s)
{
	int r0;
	int r1;
	int r2;
	int r3;
	int r4;

	r0 = atomic_read%s(state);		/* napi_thread_wait() */
	if (r0 == 3) {
%s%s		r2 = READ_ONCE(*shadow);	/* virtqueue_enable_cb_prepare() */
		if (r2 == 1) {
			WRITE_ONCE(*shadow, 0);
			WRITE_ONCE(*flags, 0);
		}
		r3 = atomic_cmpxchg(state, 3, 0);	/* napi_complete_done() */
%s	}
}
''' % (dis, BAR[b], ', int *used' if host else '', '_acquire' if acq else '', dis if start_disable else '', '\t\tsmp_rmb();\n' if rmb else '',
       '\t\tsmp_mb();			/* virtqueue_poll() */\n\t\tr4 = READ_ONCE(*used);\n' if host else '')
    if host:
        s+='''
P2(int *used, int *flags)
{
	int r0;

	WRITE_ONCE(*used, 2);			/* host adds packet 2 */
	smp_mb();
	r0 = READ_ONCE(*flags);			/* 1 means: no interrupt */
}

exists (1:r0=3 /\\ 1:r4=1 /\\ 2:r0=1 /\\ state=0 /\\ flags=1)
'''
    else:
        s+='\nexists (1:r0=3 /\\ state=0 /\\ flags=1)\n'
    return s

# ---- event index rings. "ev" is used_event (split) ---------------------------
# et = vq->event_triggered.  "stale" = P1's earlier et=0 may overwrite P0's et=1.
def split_event(b, tail):
    pre='''	WRITE_ONCE(*et, 0);			/* end of the previous poll */
	WRITE_ONCE(*shadow, 0);
	WRITE_ONCE(*ev, 1);
	r9 = atomic_cmpxchg(state, 3, 0);
''' if tail else ''
    init='state=3; shadow=1; et=1; ev=7;' if tail else 'state=0; shadow=0; et=0; ev=1;'
    return '''{
	%s
}

P0(atomic_t *state, int *shadow, int *et, int *ev)
{
	int r0;
	int r1;
	int r2;

	WRITE_ONCE(*et, 1);			/* vring_interrupt() */
	r0 = atomic_cmpxchg(state, 0, 1);
	if (r0 == 0) {
		r1 = READ_ONCE(*shadow);
		if (r1 == 0) {
			WRITE_ONCE(*shadow, 1);
			r2 = READ_ONCE(*et);
			if (r2 == 0)
				WRITE_ONCE(*ev, 0);
		}
%s		atomic_or(2, state);
	}
}

P1(atomic_t *state, int *shadow, int *et, int *ev)
{
	int r0;
	int r1;
	int r2;
	int r3;
	int r9;

%s	r0 = atomic_read(state);
	if (r0 == 3) {
		r1 = READ_ONCE(*shadow);
		if (r1 == 0) {
			WRITE_ONCE(*shadow, 1);
			r2 = READ_ONCE(*et);
			if (r2 == 0)
				WRITE_ONCE(*ev, 0);
		}
		WRITE_ONCE(*et, 0);
		WRITE_ONCE(*shadow, 0);
		WRITE_ONCE(*ev, 2);
		r3 = atomic_cmpxchg(state, 3, 0);
	}
}

exists (%s1:r0=3 /\\ 1:r3=3 /\\ state=0 /\\ ~(ev=2))
''' % (init, BAR[b], pre, '1:r9=3 /\\ ' if tail else '')

# packed ring with event index: flags 0 enable, 1 disable, 2 desc
def packed_event(b, tail):
    pre='''	WRITE_ONCE(*et, 0);			/* end of the previous poll */
	WRITE_ONCE(*off, 1);
	smp_wmb();
	WRITE_ONCE(*shadow, 2);
	WRITE_ONCE(*flags, 2);
	r9 = atomic_cmpxchg(state, 3, 0);
''' if tail else ''
    init='state=3; shadow=1; flags=1; et=1; off=0;' if tail else 'state=0; shadow=2; flags=2; et=0; off=1;'
    dis='''		r1 = READ_ONCE(*shadow);
		if (r1 != 1) {
			WRITE_ONCE(*shadow, 1);
			r2 = READ_ONCE(*et);
			if (r2 == 0)
				WRITE_ONCE(*flags, 1);
		}
'''
    return '''{
	%s
}

P0(atomic_t *state, int *shadow, int *et, int *flags)
{
	int r0;
	int r1;
	int r2;

	WRITE_ONCE(*et, 1);			/* vring_interrupt() */
	r0 = atomic_cmpxchg(state, 0, 1);
	if (r0 == 0) {
%s%s		atomic_or(2, state);
	}
}

P1(atomic_t *state, int *shadow, int *et, int *flags, int *off)
{
	int r0;
	int r1;
	int r2;
	int r3;
	int r4;
	int r9;

%s	r0 = atomic_read(state);
	if (r0 == 3) {
%s		WRITE_ONCE(*et, 0);
		WRITE_ONCE(*off, 2);
		smp_wmb();
		r4 = READ_ONCE(*shadow);
		if (r4 == 1) {
			WRITE_ONCE(*shadow, 2);
			WRITE_ONCE(*flags, 2);
		}
		r3 = atomic_cmpxchg(state, 3, 0);
	}
}

exists (%s1:r0=3 /\\ 1:r3=3 /\\ state=0 /\\ ~(flags=2))
''' % (init, dis, BAR[b], pre, dis, '1:r9=3 /\\ ' if tail else '')

for b in BAR:
    w(f'veth+{b}', f'Control. veth rx_notify_masked, barrier: {b}', veth(b))
    w(f'virtio-flags-rx+{b}', f'virtio_net receive, split or packed ring without EVENT_IDX, barrier: {b}', flags(b,False))
    w(f'virtio-flags-rx-host+{b}', f'As virtio-flags-rx, with the host adding packet 2, barrier: {b}', flags(b,True))
    w(f'virtio-flags-rx-old+{b}', f'As virtio-flags-rx, but without the disable at the start of the poll (before 1eb8fc67ca41), barrier: {b}', flags(b,False,False))
    w(f'virtio-flags-rx-old-rmb+{b}', f'As virtio-flags-rx-old, with the smp_rmb() that taking a packet off the ring gives, barrier: {b}', flags(b,False,False,True))
    w(f'virtio-split-event-rx+{b}', f'virtio_net receive, split ring with EVENT_IDX, one poll, barrier: {b}', split_event(b,False))
    w(f'virtio-split-event-rx-tail+{b}', f'As above, starting at the end of the previous poll, barrier: {b}', split_event(b,True))
    w(f'virtio-packed-event-rx+{b}', f'virtio_net receive, packed ring with EVENT_IDX, one poll, barrier: {b}', packed_event(b,False))
    w(f'virtio-packed-event-rx-tail+{b}', f'As above, starting at the end of the previous poll, barrier: {b}', packed_event(b,True))
