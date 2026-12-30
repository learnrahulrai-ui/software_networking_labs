. $LAB/lib.sh
cp $LAB/vfy /dev/shm/vfy
nb nba 128 0 2>/dev/null; nb nbb 128 0 2>/dev/null; dmesg -n 1
python3 - <<'P'
import os,random,subprocess,time,sys,glob
E=os.environ; seed=int(E.get('SEED','1')); secs=float(E.get('SECS','40')); R=random.Random(seed); V='/dev/shm/vfy'; C='/sys/kernel/config/nvmet/'; tr=E.get('TR') or R.choice(['loop','tcp'])
def sh(c,t=25):
    try: p=subprocess.run(c,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=t,text=True); return p.returncode,p.stdout.strip()[-200:]
    except subprocess.TimeoutExpired: return 99,'TIMEOUT '+c[:150]
def wr(f,v):
    try: open(f,'w').write(v); return 0
    except Exception as e: return str(e)[-60:]
def rd(f):
    try: return open(f).read().strip()
    except Exception: return 'ERR'
sh('ip link set lo up'); S=C+'subsystems/s1'; os.mkdir(S); wr(S+'/attr_allow_any_host','1')
back=E.get('BACK') or R.choice(['bdev','file'])
os.makedirs('/mnt/f',exist_ok=True)
if back=='file': sh('mkfs.ext4 -q /dev/nba; mount /dev/nba /mnt/f; truncate -s 90M /mnt/f/img'); path='/mnt/f/img'
else: path='/dev/nba'
def mkns(n,p): d=f'{S}/namespaces/{n}'; os.mkdir(d); wr(d+'/device_path',p); wr(d+'/ana_grpid','1'); return wr(d+'/enable','1')
print('ns',mkns(1,path),tr,back)
for i in (1,2):
    p=C+f'ports/{i}'; os.mkdir(p); wr(p+'/addr_trtype',tr); 
    if tr=='tcp': wr(p+'/addr_traddr','127.0.0.1'); wr(p+'/addr_trsvcid',str(4419+i)); wr(p+'/addr_adrfam','ipv4')
    else: wr(p+'/addr_traddr',f'p{i}')
    os.symlink(S,p+'/subsystems/s1')
HN='nqn.2014-08.org.nvmexpress:uuid:11111111-2222-3333-4444-555555555555'; HI=HN[-36:]
def conn(i): 
    a=f'nqn=s1,transport={tr},hostnqn={HN},hostid={HI}'+(',ctrl_loss_tmo=600,reconnect_delay=1' if tr=='tcp' else '')+(f',traddr=127.0.0.1,trsvcid={4419+i}' if tr=='tcp' else f',traddr=p{i}')
    try:
        f=open('/dev/nvme-fabrics','r+b',buffering=0); f.write(a.encode()); return f.read(100).decode().strip()
    except Exception as e: return str(e)[-60:]
print(conn(1),conn(2)); time.sleep(1); DEV='/dev/nvme0n1'; print('' if os.path.exists(DEV) else 'BAD setup',os.path.exists(DEV),rd('/sys/block/nvme0n1/size'))
def ctrls(): return {rd(c+'/address').split(',src')[0]:c for c in glob.glob('/sys/class/nvme/nvme*')}
def ana(i): return rd(C+f'ports/{i}/ana_groups/1/ana_state')
sz=int(rd('/sys/block/nvme0n1/size') or 0)
v=subprocess.Popen([V,DEV,'/tmp/state','run',str(int(secs)+20),'6',E.get('W','50,30,3,3,4'),'64',str(seed)],stdout=open('/tmp/vfy.log','w'),stderr=subprocess.STDOUT,env=dict(os.environ,STOPFILE='/tmp/stop'))
grown=0
def op():
    global grown
    k=R.choice(E.get('OPS','ana ana ana pol del rescan grow ns2 sched retry queue').split()); live=len(ctrls())
    good=[i for i in(1,2) if ana(i) in('optimized','non-optimized')]
    if k=='ana':
        i=R.choice((1,2)); st=R.choice(['optimized','non-optimized','inaccessible','change'])
        if st in('inaccessible','change') and (live<2 or not [g for g in good if g!=i]): st='optimized'
        return f'port{i} {st}',wr(C+f'ports/{i}/ana_groups/1/ana_state',st)
    if k=='pol': p=R.choice(['numa','round-robin','queue-depth']); return p,wr(glob.glob('/sys/class/nvme-subsystem/nvme-subsys*')[0]+'/iopolicy',p)
    if k=='del' and live==2 and len(good)==2:
        c=R.choice(list(ctrls().values())); r=wr(c+'/delete_controller','1'); time.sleep(R.random()); return os.path.basename(c),r,[conn(i) for i in (1,2)]
    if k=='rescan': c=R.choice(list(ctrls().values())); return wr(c+'/rescan_controller','1')
    if k=='grow' and back=='file' and grown<4: grown+=1; sh(f'truncate -s {90+grown*4}M /mnt/f/img'); r=wr(S+'/namespaces/1/revalidate_size','1'); time.sleep(.3); return grown,r,rd('/sys/block/nvme0n1/size')
    if k=='ns2':
        if os.path.exists(S+'/namespaces/2'): wr(S+'/namespaces/2/enable','0'); os.rmdir(S+'/namespaces/2'); return 'ns2 gone'
        return 'ns2',mkns(2,'/dev/nbb')
    if k=='queue': return wr('/sys/block/nvme0n1/queue/max_sectors_kb',R.choice(['4','64','512']))
    if k=='retry': i=R.choice((1,2)); return 'ana_grpid',wr(S+'/namespaces/1/ana_grpid','1')
T=time.time()
while time.time()-T<secs and v.poll() is None:
    a=time.time(); r=op()
    if r is None: continue
    print(f'{a-T:5.1f} +{time.time()-a:4.1f}',str(r)[:150],'|',ana(1),ana(2),len(ctrls()))
    time.sleep(R.random()*0.8)
open('/tmp/stop','w').write('1')
for i in (1,2): wr(C+f'ports/{i}/ana_groups/1/ana_state','optimized')
try: v.wait(12)
except: print('BAD io hangs'); print(sh('echo w > /proc/sysrq-trigger; dmesg | tail -100 | cut -c1-120')[1]); os.system('dmesg | tail -90'); sys.exit(1)
o=open('/tmp/vfy.log').read(); print(o[:700])
if 'bad=0 ioerr=0' not in o: print('BAD live')
r=sh(f'{V} {DEV} /tmp/state check'); print('check',r[1]); 
if r[0]: print('BAD check')
P
dmesg | grep -E "WARNING|BUG|INFO: task|Call Trace" | head -5 | sed 's/^/BAD kernel /'
