. $LAB/lib.sh
dmesg -n 1; NBDISC=${NBDISC:-1}; nb nba ${NBA:-560} 0 2>/dev/null; nb nbb 200 20 2>/dev/null
python3 - <<'P'
import os,random,subprocess,time,sys
E=os.environ; seed=int(E.get('SEED','1')); secs=float(E.get('SECS','35')); R=random.Random(seed); V=os.environ['LAB']+'/vfy'
def sh(c,t=25):
    try: p=subprocess.run(c,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=t,text=True); return p.returncode,p.stdout.strip()[-160:]
    except subprocess.TimeoutExpired: return 99,'TIMEOUT '+c[:150]
def wr(f,v):
    try: open(f,'w').write(v); return 0
    except Exception as e: return str(e)[-50:]
def rd(f):
    try: return open(f).read().strip()
    except Exception: return 'ERR'
st=E.get('ST') or R.choice(['loop','loop','loop','crypt','cryptloop','zram','part']); fs=E.get('FS') or R.choice(['ext4','xfs','btrfs']); L=''; mp='/mnt/a'; os.makedirs(mp,exist_ok=True)
if 'loop' in st:
    sh(f'mkfs.{fs} -q /dev/nba; mount -o {R.choice(["discard","nodiscard"]) if fs!="btrfs" else "defaults"} /dev/nba {mp}'); img=mp+'/img'; pre=R.random()<.5
    sh(f'fallocate -l 80M {img}' if pre else f'truncate -s 80M {img}'); L=sh(f'losetup {R.choice(["","--direct-io=on"])} -f --show {img}')[1]; DEV=L; print('loop',L,fs,pre,sh('losetup -l --noheadings')[1])
elif st=='crypt': DEV='/dev/nbb'
elif st=='part':
    DEV='/dev/nba'
elif st=='zram':
    wr('/sys/block/zram0/comp_algorithm',R.choice(['lz4','zstd','lzo-rle'])); sh('losetup -f /dev/null'); wr('/sys/block/zram0/recomp_algorithm','algo=zstd priority=1'); b=wr('/sys/block/zram0/backing_dev','/dev/nba'); wr('/sys/block/zram0/compressed_writeback',R.choice('01')); print('backing',b,wr('/sys/block/zram0/disksize','80M')); DEV='/dev/zram0'
if 'crypt' in st:
    KEY='ab'*64; S=int(sh(f'blockdev --getsz {DEV}')[1]); B=DEV
    def tab(): o=R.sample(['allow_discards','same_cpu_crypt','submit_from_crypt_cpus','no_read_workqueue','no_write_workqueue','high_priority'],R.randrange(4)); return f'0 {S} crypt aes-xts-plain64 {KEY} 0 {B} 0 '+(f'{len(o)} '+' '.join(o) if o else '')
    print(sh(f'echo "{tab()}" | dmsetup create c; dmsetup mknodes')); DEV='/dev/mapper/c'
print('stack',st,DEV,os.path.exists(DEV)); W='50,30,3,3,4'
if not os.path.exists(DEV): print('BAD setup'); sys.exit(1)
v=subprocess.Popen([V,DEV,'/tmp/state','run',str(int(secs)+20),'6',E.get('W',W),'64',str(seed)],stdout=open('/tmp/vfy.log','w'),stderr=subprocess.STDOUT,env=dict(os.environ,STOPFILE='/tmp/stop'))
Q=lambda:'/sys/block/'+R.choice([os.path.basename(os.path.realpath(DEV)),'nba','nbb']+([os.path.basename(L)] if L else []))+'/queue/'; n=0; grown=0
def op():
    global n,grown; n+=1; o=['sched','nrreq','maxsec','wc','sync','drop']
    if L: o+=['dio','dio','trim','punch','frz','grow','bs','refl','defrag','status']
    if 'crypt' in st: o+=['reload','reload','susp']
    if st=='zram': o=['idle','wb','wb','recomp','recomp','compact','drop','limit','idle']
    k=R.choice(o)
    if k=='sched': return k,wr(Q()+'scheduler',R.choice(['none','mq-deadline','bfq','kyber']))
    if k=='nrreq': return k,wr(Q()+'nr_requests',R.choice(['4','32','256']))
    if k=='maxsec': return k,wr(Q()+'max_sectors_kb',R.choice(['4','16','128','512']))
    if k=='wc': return k,wr(Q()+'write_cache',R.choice(['write back','write through']))
    if k=='sync': os.sync(); return k
    if k=='drop': return k,wr('/proc/sys/vm/drop_caches',R.choice('123'))
    if k=='dio': return k,sh(f'losetup --direct-io={R.choice(["on","off"])} {L}')
    if k=='trim': return k,sh(f'fstrim -v {mp}')
    if k=='punch': return k,sh(f'head -c 8M /dev/urandom > {mp}/x{n%3}; sync {mp}/x{n%3}; rm {mp}/x{(n+1)%3}')
    if k=='frz': return k,sh(f'fsfreeze -f {mp}; sleep {R.random():.2f}; fsfreeze -u {mp}')
    if k=='grow' and grown<4: grown+=1; return k,sh(f'truncate -s {80+4*grown}M {mp}/img; losetup -c {L}')
    if k=='bs': return k,sh(f'losetup --sector-size {R.choice([512,4096])} {L}')
    if k=='refl' and fs!='ext4': return k,sh(f'df -m {mp} | tail -1; rm -f {mp}/copy; sync; cp --reflink=always {mp}/img {mp}/copy')
    if k=='defrag': return k,sh({'btrfs':f'btrfs filesystem defragment {mp}/img','xfs':f'xfs_fsr {mp}/img','ext4':f'e4defrag {mp}/img'}[fs])
    if k=='status': return k,sh(f'losetup -l --noheadings {L}')
    if k=='reload': return k,sh(f'echo "{tab()}" | dmsetup load c && dmsetup suspend {R.choice(["","--nolockfs","--noflush"])} c; dmsetup resume c')
    if k=='susp': return k,sh('dmsetup suspend c; sleep 0.1; dmsetup resume c')
    z='/sys/block/zram0/'
    if k=='idle': return k,wr(z+'idle','all')
    if k=='wb': return k,wr(z+'writeback',R.choice(['idle','huge','huge_idle','incompressible',f'page_indexes={R.randrange(9000)}-{R.randrange(9000,19000)}']))
    if k=='recomp': return k,wr(z+'recompress',R.choice(['type=idle','type=huge','type=huge_idle','type=idle max_pages=500','type=idle threshold=3000']))
    if k=='compact': return k,wr(z+'compact','1')
    if k=='limit': return k,rd(z+'bd_stat'),rd(z+'mm_stat')
T=time.time()
while time.time()-T<secs and v.poll() is None:
    a=time.time(); r=op()
    if r is None: continue
    print(f'{a-T:5.1f} +{time.time()-a:4.1f}',str(r)[:170])
    if 'TIMEOUT' in str(r): print('BAD command hangs'); os.system('echo w > /proc/sysrq-trigger; dmesg | tail -80'); break
    time.sleep(R.random()*0.6)
open('/tmp/stop','w').write('1')
try: v.wait(12)
except: print('BAD io hangs'); os.system('echo w > /proc/sysrq-trigger; dmesg | tail -90'); sys.exit(1)
o=open('/tmp/vfy.log').read(); print(o[:700])
if 'bad=0 ioerr=0' not in o: print('BAD live')
wr('/proc/sys/vm/drop_caches','3'); r=sh(f'{V} {DEV} /tmp/state check'); print('check',r[1])
if r[0]: print('BAD check')
if L and 'crypt' not in st:
    sh(f'losetup -d {L}; sync'); wr('/proc/sys/vm/drop_caches','3'); sh(f'umount {mp}; mount /dev/nba {mp}'); L=sh(f'losetup -f --show {mp}/img')[1]; r=sh(f'{V} {L} /tmp/state check'); print('check after remount',r[1])
    if r[0]: print('BAD check after remount')
P
dmesg | grep -E "File: .* PID" | head -3; dmesg | grep -E "WARNING|BUG|INFO: task|Call Trace|corrupt" | head -5 | sed 's/^/BAD kernel /'
