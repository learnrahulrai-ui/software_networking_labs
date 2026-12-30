. $LAB/lib.sh
cp $LAB/vfy /dev/shm/vfy
[ -n "$FIX" ] && { echo Y > /sys/module/dm_raid/parameters/reread_fix; echo "fix $(cat /sys/module/dm_raid/parameters/reread_fix)"; }
for i in $(seq 0 7); do nb nb$i 160 0 2>/dev/null; done; dmesg -n 1
python3 - <<'P'
import os,random,subprocess,time,sys
E=os.environ; seed=int(E.get('SEED','1')); secs=float(E.get('SECS','45')); R=random.Random(seed); V='/dev/shm/vfy'
CFG=subprocess.run(['bash','-c','. $LAB/lib.sh; echo "$LC"'],stdout=subprocess.PIPE,text=True).stdout.strip()
def sh(c,t=30):
    try: p=subprocess.run(c,shell=isinstance(c,str),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=t,text=True); return p.returncode,p.stdout.strip()
    except subprocess.TimeoutExpired: return 99,'TIMEOUT '+str(c)[:200]
def l(c,t=30):
    a=c.split(); r=sh(['lvm',a[0],'--config',CFG]+a[1:],t); o=' / '.join(x.strip() for x in r[1].split('\n') if 'WARNING: This meta' not in x and 'NOT backed' not in x and x.strip()); return r[0],o[-150:]
D=[f'/dev/nb{i}' for i in range(8)]
l('pvcreate -q -y '+' '.join(D)); l('vgcreate -q vg '+' '.join(D))
T0=E.get('TYPE') or R.choice(['linear','striped','raid1','raid5','raid6','raid10','thin'])
mk={'linear':'','striped':'-i2 ','raid1':'--type raid1 -m1 ','raid5':'--type raid5 -i2 ','raid6':'--type raid6 -i3 ','raid10':'--type raid10 -i2 -m1 ','thin':None}[T0]
if T0=='thin': print(l('lvcreate -y -q --type thin-pool -L 120M -n pool vg')); print(l('lvcreate -y -q -V 64M --thinpool pool -n x vg'))
else: print(l(f'lvcreate -y -q {mk}-L 64M -n x vg'))
sh('dmsetup mknodes'); DEV='/dev/mapper/vg-x'; print('type',T0,os.path.exists(DEV))
v=subprocess.Popen([V,DEV,'/tmp/state','run',str(int(secs)+20),'5',E.get('W','50,30,2,3,4'),'64',str(seed)],stdout=open('/tmp/vfy.log','w'),stderr=subprocess.STDOUT,env=dict(os.environ,STOPFILE='/tmp/stop'))
def seg(): return l('lvs --noheadings -o segtype,lv_attr,stripes,copy_percent vg/x')[1].split()
n=0
def op():
    global n; n+=1; s=seg(); t=s[0] if s else '?'
    k=R.choice(E.get('OPS','pvmove pvmove conv conv conv snap cache wcache uncache extend sync refresh rate rate integ wm cset meta pool').split())
    if k=='pvmove':
        a,b=R.sample(D,2); return l(f'pvmove -i1 {a} {b}' if R.random()<.5 else f'pvmove -i1 {a}',40)
    if k=='conv' and T0!='thin':
        c=R.choice(['--type raid1 -m1','-m1','-m2','-m0','--type raid5 --stripes 2','--type raid5_n','--type raid6','--type raid6_n_6','--type raid10','--type raid4','--type striped','--type raid0_meta','--type raid0','--type linear','--stripes 3','--stripes 2','--stripesize 32k','--stripesize 64k','--type mirror -m1'])
        return c,l(f'lvconvert -y -q {c} vg/x',40)
    if k=='snap':
        a=l(f'lvcreate -y -q -s {"-L 80M" if T0!="thin" else "-kn"} -n s{n} vg/x'); time.sleep(R.random()*2); return a,l(f'lvremove -y -q vg/s{n}')
    if k=='cache': l('lvcreate -y -q -L 24M -n c vg'); return l(f'lvconvert -y -q --type cache --cachevol c --cachemode {R.choice(["writeback","writethrough"])} vg/x')
    if k=='wcache': l('lvcreate -y -q -L 24M -n c vg'); return l('lvconvert -y -q --type writecache --cachevol c vg/x')
    if k=='uncache' and 'cache' in t: return R.choice([lambda:l('lvconvert -y -q --uncache vg/x',40),lambda:l('lvconvert -y -q --splitcache vg/x',40),lambda:l('lvchange -y -q --cachemode '+R.choice(['writethrough','writeback'])+' vg/x',40)])()
    if k=='extend': return l('lvextend -y -q -L +4M vg/x')
    if k=='sync' and 'raid' in t: return l('lvchange -y -q --syncaction '+R.choice(['check','repair'])+' vg/x')
    if k=='refresh': return l('lvchange -y -q --refresh vg/x')
    if k=='rate' and 'raid' in t: return l('lvchange -y -q --'+R.choice(['max','min'])+f'recoveryrate {R.choice([1000,8000,50000,200000])} vg/x')
    if k=='integ' and 'raid' in t: return l('lvconvert -y -q --raidintegrity '+R.choice('yn')+' vg/x',40)
    if k=='wm' and t=='raid1': return l(f'lvchange -y -q --writemostly {R.choice(D)}:t vg/x')
    if k=='cset' and t=='cache': return l('lvchange -y -q --cachesettings migration_threshold='+R.choice(['0','2048','16384'])+' vg/x')
    if k=='pool' and T0=='thin': return l('lvextend -y -q -L +8M vg/pool')
    if k=='meta': return sh('dmsetup suspend vg-x; sleep 0.1; dmsetup resume vg-x')
    return None
T=time.time(); hang=0
while time.time()-T<secs and v.poll() is None:
    a=time.time(); r=op()
    if r is None: continue
    print(f'{a-T:5.1f} +{time.time()-a:4.1f}',str(r)[:230],'|',' '.join(seg()[:4]))
    if 'TIMEOUT' in str(r): print('BAD command hangs'); print(sh('echo w > /proc/sysrq-trigger; dmesg | tail -70')[1]); hang=1; break
    time.sleep(R.random())
open('/tmp/stop','w').write('1')
try: v.wait(12)
except: print('BAD io hangs'); print(sh('dmsetup table; dmsetup status; echo w > /proc/sysrq-trigger; dmesg | tail -90')[1]); sys.exit(1)
o=open('/tmp/vfy.log').read(); print(o[:900]); 
if 'bad=0' not in o: print('BAD live')
if hang: sys.exit(1)
print('check',sh(f'{V} {DEV} /tmp/state check')[1][-300:])
print(l('vgchange -an vg',40)); print(l('vgchange -ay vg',40)); sh('dmsetup mknodes'); r=sh(f'{V} {DEV} /tmp/state check'); print('after restart',r[1][-300:]); 
if r[0]: print('BAD after restart')
print(' '.join(seg()))
P
dmesg | grep -E "WARNING|BUG|INFO: task|Call Trace" | head -5 | sed 's/^/BAD kernel /'
