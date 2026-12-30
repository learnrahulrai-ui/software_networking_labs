#!/usr/bin/env python3
"""Second find: no reordering needed.  P0 is a program that was busy polling and is leaving
(busy_poll_stop() -> virtnet_poll() -> virtqueue_napi_complete()).  P1 takes an interrupt and marks
the NAPI MISSED.  P2 is the NAPI kthread.  smp_mb() stands between all steps, so every CPU sees every
write in order: whatever still goes wrong is not a memory ordering problem.
state: 1 SCHED, 2 SCHED_THREADED, 4 MISSED."""
import os,sys
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
M='\t\tsmp_mb();\n'
def test(name,late,desc,init,ev):
    off=lambda t:(f'{t}r5 = READ_ONCE(*shadow);\n{t}smp_mb();\n{t}if (r5 == 0) {{\n{t}\tWRITE_ONCE(*shadow, 1);\n{t}\tsmp_mb();\n'+
         (f'{t}\tr6 = READ_ONCE(*et);\n{t}\tsmp_mb();\n{t}\tif (r6 == 0)\n{t}\t\tWRITE_ONCE(*ev, 0);\n' if ev else f'{t}\tWRITE_ONCE(*flags, 1);\n')+f'{t}\tsmp_mb();\n{t}}}\n')
    on=lambda t,v:((f'{t}WRITE_ONCE(*et, 0);\n{t}smp_mb();\n' if ev else '')+f'{t}WRITE_ONCE(*shadow, 0);\n{t}smp_mb();\n{t}WRITE_ONCE(*{"ev" if ev else "flags"}, {v if ev else 0});\n{t}smp_mb();\n')
    args='atomic_t *state, int *shadow, '+('int *et, int *ev' if ev else 'int *flags')
    irq='''	r0 = READ_ONCE(*ev);			/* host looks at used_event */
	if (r0 == 1) {
		WRITE_ONCE(*et, 1);		/* vring_interrupt() */
		smp_mb();
		r1 = atomic_cmpxchg(state, 1, 5);	/* napi_schedule_prep(): MISSED */
	}
''' if ev else '''	r0 = READ_ONCE(*flags);			/* host looks at the flag */
	if (r0 == 0)
		r1 = atomic_cmpxchg(state, 1, 5);	/* napi_schedule_prep(): MISSED */
'''
    s=f'''C {name}

(*
 * {desc}
 *)

{{
	{init}
}}

P0({args})
{{
	int r1;
	int r5;
	int r6;

{on(chr(9),1)}	r1 = atomic_cmpxchg(state, 5, 1);	/* napi_complete_done() finds MISSED */
	if (r1 == 5) {{
		atomic_or(2, state);		/* __napi_schedule(): kthread owns it now */
		smp_mb();
{off(chr(9)*2) if late else ''}	}}
}}

P1({args})
{{
	int r0;
	int r1;

{irq}}}

P2({args})
{{
	int r0;
	int r3;
	int r5;
	int r6;

	r0 = atomic_read(state);		/* napi_thread_wait() */
	smp_mb();
	if (r0 == 3) {{
{off(chr(9)*2)}{on(chr(9)*2,2)}		r3 = atomic_cmpxchg(state, 3, 0);	/* napi_complete_done() */
	}}
}}

exists (2:r0=3 /\\ 2:r3=3 /\\ state=0 /\\ {'~(ev=2)' if ev else 'flags=1'})
'''
    open(f'{out}/{name}.litmus','w').write(s)
for ev in (0,1):
    n='event' if ev else 'flags'; init='state=1; shadow=1; '+('et=0; ev=0;' if ev else 'flags=1;')
    test(f'handoff-{n}-as-in-source',True,f'busy poller turns callbacks off after handing NAPI to the kthread ({"EVENT_IDX" if ev else "no EVENT_IDX"})',init,ev)
    test(f'handoff-{n}-fixed',False,f'as above, without the late disable ({"EVENT_IDX" if ev else "no EVENT_IDX"})',init,ev)
