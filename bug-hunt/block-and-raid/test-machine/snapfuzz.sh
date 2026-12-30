. $LAB/lib.sh
dmesg -n 1; NBDISC=${NBDISC:-1}; for i in 0 1 2; do nb nb$i ${SZ:-260} 0 2>/dev/null; done
export LVMC="$LC"
python3 - <<'P'
import os,random,subprocess,time,sys,struct,shutil
E=os.environ; seed=int(E.get('SEED','1')); secs=float(E.get('SECS','45')); R=random.Random(seed); V=os.environ['LAB']+'/vfy'; C=E['LVMC']
def sh(c,t=40):
    try: p=subprocess.run(c,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=t,text=True,shell=isinstance(c,str)); return p.returncode,' / '.join(x.strip() for x in p.stdout.splitlines() if 'ubd' not in x and 'WARNING' not in x and 'mknod' not in x and x.strip())[-200:]
    except subprocess.TimeoutExpired: return 99,'TIMEOUT '+str(c)[-150:]
def l(c,t=40): a=c.split(); return sh(['lvm',a[0],'--config',C]+a[1:],t)
kind=E.get('KIND') or R.choice(['thin','thin','snap']); ck=R.choice(['64k','128k','192k','512k','1m']); SZ=48
print('kind',kind,ck,l('vgcreate -y -q -s 1m vg /dev/nb0 /dev/nb1 /dev/nb2'))
vols={}; run={}; serial=0; W=E.get('W') or R.choice(['45,25,20,6,4','60,30,4,2,4','30,20,40,6,4','70,25,0,0,5'])
class Vol: pass
def start(n):
    if n in run or vols[n].get('full'): return
    global serial; serial+=1; sf=f'/tmp/stop.{serial}'; e=dict(os.environ,STOPFILE=sf,GROW='1')
    run[n]=(subprocess.Popen([V,f'/dev/mapper/vg-{n}',f'/tmp/st.{n}','run','300','3',W,'64',str(R.randrange(10**6))],stdout=open(f'/tmp/v.{n}','a'),stderr=subprocess.STDOUT,env=e),sf)
    for i in range(100):
        if os.path.exists(f'/tmp/st.{n}') and os.path.getsize(f'/tmp/st.{n}'): break
        time.sleep(.02)
def stop(n):
    if n not in run: return 0
    p,sf=run.pop(n); open(sf,'w').write('1')
    try: p.wait(25)
    except: print('BAD io hangs on',n); os.system('dmsetup table; dmsetup status; echo w > /proc/sysrq-trigger; dmesg | tail -90'); sys.exit(1)
    o=open(f'/tmp/v.{n}').read(); os.remove(f'/tmp/v.{n}')
    if 'bad=0 ioerr=0' not in o and kind=='snap' and 'bad=0' in o and 'Invalid' in sh(f'dmsetup status vg-{n}')[1]: print('full',n); vols[n]['full']=1; return
    if 'bad=0 ioerr=0' not in o: print('BAD live',n,vols.get(n),o[:900],sh('dmsetup status')); sys.exit(1)
def check(n,crash=False):
    if not vols[n]['kn'] or vols[n].get('full'): return
    r=sh([V,f'/dev/mapper/vg-{n}',f'/tmp/st.{n}','check']+(['crash'] if crash else []))
    if r[0] and kind=='snap' and 'Invalid' in sh(f'dmsetup status vg-{n}')[1]: print('full',n); vols[n]['full']=1; return
    if r[0]:
        print('BAD check',n,vols[n],r[1][-600:],sh('dmsetup status; dmsetup table')); sys.exit(1)
    return r[1][-60:]
def clone(a,b,live=None):
    d=bytearray(open(f'/tmp/st.{a}','rb').read()); add=R.randrange(1,50)*1000
    for o in range(32,len(d),32):
        iss,done=struct.unpack_from('<II',d,o)
        if live:
            i0,d0,u0,x0,z0,b0,k0=struct.unpack_from('<IIIIIBB',live,o); done=d0; struct.pack_into('<III',d,o,iss,d0,d0); d[o+21]=k0
        struct.pack_into('<I',d,o,iss+(0 if live else add)); d[o+20]=0
    if live: struct.pack_into('<Q',d,16,2**60)
    open(f'/tmp/st.{b}','wb').write(d)
def new(n): vols[n]={'kn':True,'live':False,'of':None}
cnt=0
if kind=='thin':
    print(l(f'lvcreate -y -q --type thin-pool -L 150m -c {ck} --poolmetadatasize 4m {R.choice(["","-Zn"])} --discards {R.choice(["passdown","passdown","nopassdown"])} -n pool vg'))
    if R.random()<.4:
        print('external origin',l('lvcreate -y -q -L 48m -n ext vg')); new('ext'); start('ext'); time.sleep(4); stop('ext'); print(l('lvchange -y -q -pr vg/ext'),l('lvchange -y -q -an vg/ext'))
        for n in ('a','b'): print(l(f'lvcreate -y -q -s --thinpool vg/pool -kn -n {n} vg/ext')); new(n); clone('ext',n)
        vols['ext']['ro']=True; print(l('lvchange -y -q -ay -K vg/ext')); 
    else:
        for n in ('a','b'): print(l(f'lvcreate -y -q -V {SZ}m --thinpool vg/pool -n {n} vg')); new(n)
else:
    t=R.choice(['--type linear','--type striped -i2','--type raid1 -m1','--type raid5 -i2'])
    print(t,l(f'lvcreate -y -q {t} -L {SZ}m -n a vg')); new('a')
    print(l(f'lvcreate -y -q -L 32m -n b vg')); new('b')
for n in list(vols):
    if not vols[n].get('ro'): start(n)
def rws(): return [n for n in vols if not vols[n].get('ro') and not vols[n].get('full')]
def op():
    global cnt; k=R.choice(['snap','snap','live','check','check','del','ext','merge','merge','react','disc','grow','susp','rot'])
    v=R.choice(rws()); org=[n for n in rws() if kind=='thin' or vols[n]['of'] is None]
    if k in('snap','live') and len(vols)<(8 if kind=='thin' else 6):
        v=R.choice(org); cnt+=1; n=f's{cnt}'; was=v in run
        if k=='live' and not was: return
        lb=None
        if k=='snap': stop(v)
        else: lb=open(f'/tmp/st.{v}','rb').read()
        r=l(f'lvcreate -y -q -s -kn -n {n} vg/{v}' if kind=='thin' else f'lvcreate -y -q -s -L {R.choice([60,60,60,40])}m {R.choice(["","-c4k","-c64k","-c512k"])} -n {n} vg/{v}')
        if r[0]==0:
            clone(v,n,lb); vols[n]={'kn':True,'live':bool(lb),'of':v}; q=check(n,bool(lb))
            if lb: vols[n]['kn']=False; os.remove(f'/tmp/st.{n}'); 
            if R.random()<.6: start(n) if not lb else start(n); vols[n]['kn']=True
            r=(r,q)
        if was and k=='snap': start(v)
        return k,v,n,r
    if k=='check': v=R.choice(list(vols)); w=v in run; stop(v); q=check(v) if os.path.exists(f'/tmp/st.{v}') else None; (start(v) if (w or R.random()<.3) and not vols[v].get('ro') else 0); return k,v,q
    if k=='del':
        c=[n for n in vols if vols[n]['of'] and not (kind=='snap' and False)]
        if len(vols)<4 or not c: return
        v=R.choice(c); stop(v); check(v) if os.path.exists(f'/tmp/st.{v}') and R.random()<.5 else 0; r=l(f'lvremove -y -q vg/{v}')
        if r[0]==0:
            vols.pop(v); os.path.exists(f'/tmp/st.{v}') and os.remove(f'/tmp/st.{v}')
            for n in vols:
                if vols[n]['of']==v: vols[n]['of']='gone'
        else: start(v)
        return k,v,r
    if k=='ext': return k,l('lvextend -y -q -L +16m vg/pool' if R.random()<.7 else 'lvextend -y -q --poolmetadatasize +2m vg/pool') if kind=='thin' else l(f'lvextend -y -q -L +8m vg/{v}') if vols[v]['of'] else None
    if k=='merge':
        c=[n for n in rws() if vols[n]['of'] in vols and not vols[vols[n]['of']].get('ro') and os.path.exists(f'/tmp/st.{n}')]
        if not c: return
        s=R.choice(c); o=vols[s]['of']; w=o in run; stop(s); stop(o)
        if kind=='snap':
            for n in [n for n in vols if vols[n]['of']==o and n!=s]: stop(n)
        r=l(f'lvconvert -y -q --merge {"" if kind=="thin" else "-b"} vg/{s}')
        if r[0]==0 and 'delayed' not in r[1] and 'next activation' not in r[1]:
            shutil.copy(f'/tmp/st.{s}',f'/tmp/st.{o}'); vols.pop(s); os.remove(f'/tmp/st.{s}')
            for n in vols:
                if vols[n]['of']==s: vols[n]['of']='gone' if kind=='thin' else o
            check(o); start(o)
            if kind=='snap':
                time.sleep(R.random()*2); r=(r,l('lvconvert -y -q --merge -i1 vg/'+s) if False else sh('dmsetup status vg-'+o)); 
                for i in range(20):
                    if 'snapshot-merge' not in sh('dmsetup status vg-'+o)[1]: break
                    time.sleep(1)
                r=(r,sh('dmsetup status vg-'+o))
        elif w: start(o)
        return k,s,'->',o,r
    if k=='react':
        w=list(run); [stop(n) for n in w]; r=(l('vgchange -an vg'),l('vgchange -ay -K vg')); q=[check(n) for n in vols if os.path.exists(f'/tmp/st.{n}') and R.random()<.5]; [start(n) for n in w]; return k,r,len(q)
    if k=='disc' and kind=='thin': return k,l(f'lvchange -y -q --discards {R.choice(["passdown","nopassdown"])} vg/pool')
    if k=='grow':
        if kind!='thin' or vols[v]['of'] or vols[v].get('big'): return
        w=v in run; stop(v); r=l(f'lvextend -y -q -L +8m vg/{v}'); vols[v]['big']=1; (start(v) if w else 0); return k,v,r
    if k=='susp': return k,v,sh(f'dmsetup suspend {R.choice(["","--nolockfs"])} vg-{v}; sleep 0.1; dmsetup resume vg-{v}')
    if k=='rot':
        a=[n for n in rws() if n not in run]
        if a: start(R.choice(a)); 
        if len(run)>3: stop(R.choice(list(run)))
        return k,list(run)
def room():
    if kind!='thin': return
    t=sh('dmsetup status vg-pool-tpool')[1].split()
    try: u,z=map(int,t[5].split('/')); mu,mz=map(int,t[4].split('/'))
    except Exception: print('status?',t); return
    if mu>mz*.7: print('meta',l('lvextend -y -q --poolmetadatasize +2m vg/pool'))
    if u>z*.6:
        r=l('lvextend -y -q -L +48m vg/pool'); print('room',u,z,r)
        if r[0] and u>z*.75:
            c=[n for n in vols if vols[n]['of']]
            for v in c[:3]: stop(v); print('drop',v,l(f'lvremove -y -q vg/{v}')); vols.pop(v); os.path.exists(f'/tmp/st.{v}') and os.remove(f'/tmp/st.{v}')
            for n in vols:
                if vols[n]['of'] not in vols and vols[n]['of']: vols[n]['of']='gone'
T=time.time()
while time.time()-T<secs:
    room(); a=time.time(); r=op()
    if r is None: continue
    print(f'{a-T:5.1f} +{time.time()-a:4.1f}',str(r)[:260])
    if 'TIMEOUT' in str(r): print('BAD command hangs'); os.system('dmsetup table; dmsetup status; echo w > /proc/sysrq-trigger; dmesg | tail -90'); sys.exit(1)
    time.sleep(R.random())
for n in list(run): stop(n)
for n in vols: print('final',n,check(n) if os.path.exists(f'/tmp/st.{n}') else '')
print(sh('dmsetup status')[1])
if kind=='thin':
    l('vgchange -an vg'); l('lvchange -y -ay vg/pool_tmeta'); print('thin_check',sh('thin_check -q /dev/mapper/vg-pool_tmeta; echo rc $?'))
P
dmesg | grep -E "WARNING|BUG|INFO: task|Call Trace|corrupt|error" | head -5 | sed 's/^/BAD kernel /'
