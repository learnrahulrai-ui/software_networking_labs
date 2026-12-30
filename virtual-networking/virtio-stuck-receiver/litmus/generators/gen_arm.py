#!/usr/bin/env python3
"""AArch64 versions of the tests, in the instructions the kernel uses with LSE atomics:
cmpxchg() -> CASAL, set_bit() -> STSET (no ordering), smp_wmb() -> DMB ISHST,
smp_mb__before_atomic() -> DMB ISH.

herd7 is slow on many branches, so each way through the shadow-flag tests is its own
straight-line test.  The branch instruction stays (it jumps to the next line), so the
ordering that a branch gives stays too, and the register condition picks the path.
A case is stuck if any of its paths can reach the final state."""
import os,sys,itertools
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
BAR={'none':[],'wmb':['DMB ISHST'],'mbatomic':['DMB ISH']}
def table(cols):
    n=max(map(len,cols)); cols=[c+['']*(n-len(c)) for c in cols]
    ws=[max(len(x) for x in c+['P0'])+1 for c in cols]
    rows=[' '+' | '.join(f'P{i}'.ljust(ws[i]) for i in range(len(cols)))+' ;']
    rows+=[' '+' | '.join(c[k].ljust(ws[i]) for i,c in enumerate(cols))+' ;' for k in range(n)]
    return '\n'.join(rows)
def w(name,desc,init,cols,cond):
    open(f'{out}/{name}.litmus','w').write(f'AArch64 {name}\n"{desc}"\n{{\n{init}\n}}\n{table(cols)}\nexists ({cond})\n')
n=[0]
def br(reg,op='CBNZ'):
    n[0]+=1; l=f'L{n[0]}'; return [f'{op} {reg},{l}',f'{l}:']
PREP=['MOV W3,#0','MOV W4,#1','CASAL W3,W4,[X0]']+br('W3')
SCHED=['MOV W7,#2','STSET W7,[X0]']
WAIT=['LDR W3,[X0]']+br('W3')
DONE=['MOV W10,#3','CASAL W10,WZR,[X0]']
ONE=['MOV W6,#1']
for b,B in BAR.items():
    n[0]=2   # L1 and L2 belong to PREP and WAIT
    w(f'arm64-veth+{b}','control: veth rx_notify_masked','0:X0=state; 0:X1=masked;\n1:X0=state; 1:X1=masked;',
      [PREP+ONE+['STR W6,[X1]']+B+SCHED, WAIT+DONE+['STR WZR,[X1]','DMB ISH']],
      '0:X3=0 /\\ 1:X3=3 /\\ 1:X10=3 /\\ state=0 /\\ masked=1')
    # rings without EVENT_IDX (split and packed run the same steps)
    for a,c,d in itertools.product((0,1),repeat=3):
        dis=lambda v:['LDR W5,[X1]']+br('W5')+(['STR W6,[X1]','STR W6,[X2]'] if v==0 else [])
        en=['LDR W9,[X1]']+br('W9','CBZ')+(['STR WZR,[X1]','STR WZR,[X2]'] if d==1 else [])
        path=f'0:X3=0 /\\ 0:X5={a} /\\ 1:X3=3 /\\ 1:X5={c} /\\ 1:X9={d} /\\ 1:X10=3 /\\ state=0 /\\ flags=1'
        w(f'arm64-virtio-flags-rx-path{a}{c}{d}+{b}','virtio_net receive, split or packed ring without EVENT_IDX',
          '0:X0=state; 0:X1=shadow; 0:X2=flags;\n1:X0=state; 1:X1=shadow; 1:X2=flags;',
          [ONE+PREP+dis(a)+B+SCHED, ONE+WAIT+dis(c)+en+DONE], path)
        w(f'arm64-virtio-flags-rx-host-path{a}{c}{d}+{b}','as above, and the host adds packet 2 without raising an interrupt',
          'used=1;\n0:X0=state; 0:X1=shadow; 0:X2=flags;\n1:X0=state; 1:X1=shadow; 1:X2=flags; 1:X12=used;\n2:X2=flags; 2:X12=used;',
          [ONE+PREP+dis(a)+B+SCHED, ONE+WAIT+dis(c)+en+DONE+['DMB ISH','LDR W13,[X12]'],
           ['MOV W0,#2','STR W0,[X12]','DMB ISH','LDR W1,[X2]']],
          path+' /\\ 1:X13=1 /\\ 2:X1=1')
    # split ring with EVENT_IDX. a/c: shadow read (0 = not yet off), e/f: event_triggered read
    for tail in (0,1):
      for (a,e),(c,f) in itertools.product(((0,0),(0,1),(1,9)),repeat=2):
        dis=lambda s,t:['LDR W5,[X1]']+br('W5')+([] if s else ['STR W6,[X1]','LDR W8,[X11]']+br('W8')+([] if t else ['STR WZR,[X2]']))
        en=['STR WZR,[X11]','STR WZR,[X1]','MOV W9,#2','STR W9,[X2]']
        pre=['STR WZR,[X11]','STR WZR,[X1]','STR W6,[X2]','MOV W15,#3','CASAL W15,WZR,[X0]'] if tail else []
        cond=f'0:X3=0 /\\ 0:X5={a} /\\ 1:X3=3 /\\ 1:X5={c} /\\ 1:X10=3 /\\ state=0 /\\ ev=0'
        if a==0: cond+=f' /\\ 0:X8={e}'
        if c==0: cond+=f' /\\ 1:X8={f}'
        if tail: cond+=' /\\ 1:X15=3'
        w(f'arm64-virtio-split-event-rx{"-tail" if tail else ""}-path{a}{e}{c}{f}+{b}',
          'virtio_net receive, split ring with EVENT_IDX, '+('from the end of the previous poll' if tail else 'one poll'),
          ('state=3; shadow=1; et=1; ev=7;' if tail else 'ev=1;')+'\n0:X0=state; 0:X1=shadow; 0:X2=ev; 0:X11=et;\n1:X0=state; 1:X1=shadow; 1:X2=ev; 1:X11=et;',
          [ONE+['STR W6,[X11]']+PREP+dis(a,e)+B+SCHED, ONE+pre+WAIT+dis(c,f)+en+DONE], cond)
