. $LAB/lib.sh
cp $LAB/vfy /dev/shm/vfy
[ -n "$FIX" ] && { echo Y > /sys/module/raid10/parameters/reshape_fix; echo "fix $(cat /sys/module/raid10/parameters/reshape_fix)"; }
# env: LV N SEED SECS BM
ND=${ND:-8}; for i in $(seq 0 $((ND-1))); do nb nb$i ${SZ:-64} 0 2>/dev/null; done
python3 - <<'P'
import os,random,subprocess,time,sys
E=os.environ; lv=E.get('LV','5'); n=int(E.get('N','4')); seed=int(E.get('SEED','1')); secs=float(E.get('SECS','35')); bm=E.get('BM','internal')
R=random.Random(seed); S='/sys/block/md0/md/'; V='/dev/shm/vfy'
def sh(c,t=25):
    try: p=subprocess.run(c,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=t,text=True); return p.returncode,p.stdout.strip()
    except subprocess.TimeoutExpired: return 99,'TIMEOUT'
def rd(f):
    try: return open(S+f).read().strip()
    except Exception as e: return 'ERR'
def wr(f,v):
    try: open(S+f,'w').write(v); return 0
    except Exception as e: return str(e)
nd=int(E.get('ND','8')); D=[f'/dev/nb{i}' for i in range(nd)]
lay=E.get('LAY',''); chunk=E.get('CHUNK','64')
c=f"mdadm -C /dev/md0 -l {lv} -n {n} {'-c '+chunk if lv!='1' else ''} {'--layout='+lay if lay else ''} -b {bm} --size={E.get('CSZ','40960')} --run "+' '.join(D[:n]); print(c); print(sh(c))
print('setup',open('/proc/mdstat').read().replace('\n',' | ')[:300])
env=dict(os.environ,GROW='1',STOPFILE='/tmp/stop')
def start(): 
    return subprocess.Popen([V,'/dev/md0','/tmp/state','run',str(int(secs)+20),'6',E.get('W','50,30,3,3,4'),'64',str(seed)],stdout=open('/tmp/vfy.log','w'),stderr=subprocess.STDOUT,env=env)
wr('sync_speed_min','200000'); wr('sync_speed_max','400000')
if E.get('WAITSYNC'):
    t0=time.time()
    while rd('sync_action')!='idle' and time.time()-t0<20: time.sleep(0.1)
v=start(); T=time.time(); ops=[]
def members():
    r={}
    for d in os.listdir(S):
        if d.startswith('dev-'):
            try: r[d[4:]]=(open(S+d+'/state').read().strip(),open(S+d+'/slot').read().strip())
            except: pass
    return r
redun={'1':1,'5':1,'6':2,'10':1,'4':1}[lv]
def spare_disk():
    m=members(); return [d for d in D if d[5:] not in m]
def op():
    m=members(); act=rd('sync_action'); deg=int(rd('degraded') or 0); ins=[k for k,(s,l) in m.items() if 'in_sync' in s and l!='none']; k=R.choice(E.get('OPS','check repair fail readd add replace bitmap stripe wm idle sizes grow layout freeze').split())
    if k=='check': return wr('sync_action','check')
    if k=='repair': return wr('sync_action','repair')
    if k=='idle': return wr('sync_action','idle')
    if k=='freeze': wr('sync_action','frozen'); time.sleep(R.random()); return wr('sync_action','idle')
    if k=='fail' and deg<redun and act in('idle','check','repair') and ins and deg==0: d=R.choice(ins); return d,sh(f'mdadm /dev/md0 --fail /dev/{d}')
    if k=='readd':
        f=[d for d,(s,l) in m.items() if 'faulty' in s]
        if f: a=sh(f'mdadm /dev/md0 --remove /dev/{f[0]}'); time.sleep(R.random()*0.5); return f[0],a,sh(f'mdadm /dev/md0 --re-add /dev/{f[0]}')
        return None
    if k=='add':
        f=[d for d,(s,l) in m.items() if 'faulty' in s]
        for x in f: sh(f'mdadm /dev/md0 --remove /dev/{x}')
        sp=spare_disk()
        if sp and (deg or R.random()<0.3) and len(m)<nd: d=R.choice(sp); sh(f'mdadm --zero-superblock {d}'); return d,sh(f'mdadm /dev/md0 --add {d}')
        return None
    if k=='replace' and ins:
        if not [1 for s,l in m.values() if l=='none' and 'spare' in s]:
            sp=spare_disk()
            if not sp: return None
            d=R.choice(sp); sh(f'mdadm --zero-superblock {d}'); sh(f'mdadm /dev/md0 --add {d}')
        d=R.choice(ins); return d,sh(f'mdadm /dev/md0 --replace /dev/{d}')
    if k=='bitmap': 
        b=rd('bitmap/location'); return b,sh(f"mdadm --grow /dev/md0 --bitmap={'none' if b!='none' else 'internal'}")
    if k=='stripe' and lv in '456': return wr('stripe_cache_size',str(R.choice([17,64,256,1024]))),wr('group_thread_cnt',str(R.choice([0,1,2])))
    if k=='wm' and lv=='1' and ins: d=R.choice(ins); return wr(f'dev-{d}/state',R.choice(['writemostly','-writemostly']))
    if k=='sizes' and act=='idle': 
        cur=int(rd('component_size')); 
        return cur,sh(f'mdadm --grow /dev/md0 --size={cur+R.choice([1024,4096])}') if cur<56000 else None
    if k!='grow' and act=='idle': wr('sync_speed_min','200000'); wr('sync_speed_max','400000')
    if k=='grow' and act=='idle' and deg==0:
        rn=int(rd('raid_disks').split()[0]); 
        if rn+1>nd-1: return None
        sp=spare_disk(); 
        if not sp: return None
        d=sp[0]; sh(f'mdadm --zero-superblock {d}'); a=sh(f'mdadm /dev/md0 --add {d}'); wr('sync_speed_min','1000'); wr('sync_speed_max',E.get('RS','8000')); return a,sh(f'mdadm --grow /dev/md0 -n {rn+1} --backup-file=/tmp/bk{time.time()}')
    if k=='layout' and lv in('5','6') and act=='idle' and deg==0:
        cs=int(rd('chunk_size').split()[0])//1024; return sh(f'mdadm --grow /dev/md0 -c {R.choice([32,64,128])} --backup-file=/tmp/bk{time.time()}')
    return 'skip'
bad=0; nextr=time.time()+R.uniform(5,9) if E.get('RST') else 1e18
if E.get('RST'): open('/sys/module/md_mod/parameters/start_ro','w').write(R.choice('01'))
while time.time()-T<secs:
    if v.poll() is not None: break
    if time.time()>nextr:
        st=rd('sync_action'); open('/tmp/stop','w').write('1'); v.wait(15); o=open('/tmp/vfy.log').read(); m0=list(members())
        if 'bad=0' not in o or 'ioerr=0' not in o: print('BAD live before restart',o[:400]); 
        a=sh('mdadm --stop /dev/md0'); mem=[f'/dev/{d}' for d in m0]; ro=R.random()<.3
        if R.random()<.5: b=sh(f"mdadm --assemble {'--readonly' if ro else ''} /dev/md0 "+' '.join(mem)+' '+' '.join('--backup-file='+f'/tmp/{x}' for x in os.listdir('/tmp') if x.startswith('bk'))[:200])
        else: b=[sh(f'mdadm -I {d}') for d in mem][-1]
        if not os.path.exists('/dev/md0'):
            x=[y for y in os.listdir('/dev') if y.startswith('md') and y!='md' and not y.endswith('p1')]; print('nodes',x,b)
            if x: sh(f'mdadm --stop /dev/{x[0]}'); b=sh('mdadm --assemble --run /dev/md0 '+' '.join(mem))
        time.sleep(.2); print(f'{time.time()-T:5.1f} RESTART during {st}:',a[0],str(b)[:120],'|',rd('array_state'),rd('sync_action'),rd('degraded'),rd('raid_disks'),rd('reshape_position'))
        if not os.path.exists(S+'array_state') or rd('array_state') in('inactive','clear'): print('BAD does not come back',b,open('/proc/mdstat').read()); print(sh('dmesg | tail -15')[1]); sys.exit(1)
        c=sh(f'{V} /dev/md0 /tmp/state check'); 
        if c[0]: print('BAD after restart',c[1][-500:]); break
        sh('mdadm --readwrite /dev/md0'); os.unlink('/tmp/stop'); wr('sync_speed_min','200000'); wr('sync_speed_max',R.choice(['8000','400000'])); seed+=1; v=start(); nextr=time.time()+R.uniform(4,9)
    b=len(ops); 
    try: r=op()
    except Exception as e: r=('EXC',str(e))
    if r not in('skip',None): ops.append(r); print(f'{time.time()-T:5.1f}',str(r)[:170],'|',rd('sync_action'),rd('degraded'),rd('raid_disks'))
    if '99' in str(r) and 'TIMEOUT' in str(r): print('BAD command hangs',r); bad=1; print(sh('echo w > /proc/sysrq-trigger; dmesg | tail -80')[1]); break
    time.sleep(R.random()*1.5)
open('/tmp/stop','w').write('1'); wr('sync_speed_min','200000'); wr('sync_speed_max','400000')
try: v.wait(12)
except: print('BAD io hangs',open('/proc/mdstat').read()); print(sh('echo w > /proc/sysrq-trigger; dmesg | tail -120')[1]); sys.exit(1)
print(open('/tmp/vfy.log').read()[:900])
if 'bad=0' not in open('/tmp/vfy.log').read(): print('BAD live')
t=time.time()
while rd('sync_action') not in('idle',) and time.time()-t<20: time.sleep(0.2)
print('settled',rd('sync_action'),open('/proc/mdstat').read().replace('\n',' | ')[:300])
def ck(w): r=sh(f'{V} /dev/md0 /tmp/state check'); print(w,r[1][-400:]); 
ck('all')
if rd('degraded')=='0' and rd('sync_action')=='idle':
    wr('sync_action','check'); time.sleep(0.2)
    while rd('sync_action')!='idle': time.sleep(0.1)
    mc=rd('mismatch_cnt'); print('mismatch_cnt',mc); 
    if mc!='0' and lv!='1' and lv!='10': print('BAD parity',mc)
    elif mc!='0': print('BAD mirror',mc)
    m=members(); ins=[k for k,(s,l) in m.items() if 'in_sync' in s and l!='none']; d=R.choice(ins); print('lose',d,sh(f'mdadm /dev/md0 --fail /dev/{d}')[0]); r=sh(f'{V} /dev/md0 /tmp/state check'); print('one lost',r[1][-400:]); 
    if r[0]: print('BAD after loss')
P
dmesg | grep -E "WARNING|BUG|INFO: task|Call Trace" | head -5 | sed 's/^/BAD kernel /'
