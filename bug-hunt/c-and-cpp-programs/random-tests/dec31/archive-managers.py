import os,random,subprocess,sys,time,shutil,tempfile
prog,seed,T=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); r=random.Random(seed)
NAMES=['a b.txt','report[1].pdf','report1.pdf','-x.txt','@home.txt','it\'s.txt','q"q.txt','star*.txt','starfish.txt','back\\slash.txt','ü ñ.txt','#1.txt','$HOME.txt','a&b.txt','(copy).txt','semi;colon.txt','%20.txt','.hidden','~tilde.txt','dot.','plus+.txt','{x}.txt','q?.txt','qa.txt','comma,.txt','tab\tx.txt','--.txt','!bang.txt','=eq.txt','2026-12-31.txt']
def sh(a,cwd): 
    try: return subprocess.run(a,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=12,text=True,errors='replace')
    except subprocess.TimeoutExpired as e: return None
if prog=='engrampa':
    def sh(a,cwd):
        q=subprocess.Popen(a,cwd=cwd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for i in range(12):
            time.sleep(1.3 if i==0 else .5)
            if q.poll() is not None: return True
            subprocess.run(['xdotool','key','Escape'],stderr=subprocess.DEVNULL)
        q.kill(); return None
def snap(d):
    o={}
    for p,ds,fs in os.walk(d):
        for f in fs: o[os.path.relpath(os.path.join(p,f),d)]=open(os.path.join(p,f),'rb').read()
        for x in ds:
            if not os.listdir(os.path.join(p,x)): o[os.path.relpath(os.path.join(p,x),d)+'/']=b''
    return o
def ext_(a,d,ext):
    if prog!='engrampa': return sh([prog,f'--extract-to={d}',a],w)
    if not os.path.exists(a): return True
    if r.random()<.5:
        x=d+'/hidden arch.'+ext; shutil.copy(a,x); z=sh([prog,'--extract-here',x],d); os.remove(x)
        l=os.listdir(d)
        if l==['hidden arch']:
            for q in os.listdir(d+'/hidden arch'): os.rename(d+'/hidden arch/'+q,d+'/'+q)
            os.rmdir(d+'/hidden arch')
        log.append('here'); return z
    import zipfile,tarfile
    if ext in('zip','jar','cbz'): zipfile.ZipFile(a).extractall(d)
    elif ext=='7z': subprocess.run(['7z','x','-y','-o'+d,a],stdout=subprocess.DEVNULL)
    else: subprocess.run(['tar','xf',a,'-C',d])
    log.append('py'); return True
t0=time.time(); n=bad=to=0
while time.time()-t0<T:
    w=tempfile.mkdtemp(); s=w+'/s'; os.mkdir(s)
    for nm in r.sample(NAMES,r.randrange(1,6)):
        k=r.random()
        if k<.7: open(f'{s}/{nm}','w').write(nm+str(r.random()))
        else: os.mkdir(f'{s}/{nm}'); [open(f'{s}/{nm}/{m}','w').write(m) for m in r.sample(NAMES,r.randrange(0,3))]
    ext=r.choice(['zip','7z','tar','tar.gz','tar.xz','tar.zst','tar.bz2','jar','cbz'] )
    a=f'{w}/arch.{ext}'; want=snap(s); top=[f'{s}/{x}' for x in os.listdir(s)]
    x=sh([prog,f'--add-to={a}']+top,s)
    log=[] 
    if r.random()<.5 and x is not None:
        # change some and add again (update)
        nm=r.choice(top); 
        if os.path.isfile(nm): open(nm,'a').write('NEW')
        want=snap(s); x=sh([prog,f'--add-to={a}',nm],s); log.append('again '+nm)
    if x is None: to+=1; shutil.rmtree(w); continue
    d=w+'/out'; os.mkdir(d); y=ext_(a,d,ext)
    if y is None: to+=1; shutil.rmtree(w); continue
    got=snap(d); n+=1
    if got!=want:
        bad+=1; miss=[k for k in want if k not in got]; extra=[k for k in got if k not in want]; ch=[k for k in want if k in got and got[k]!=want[k]]
        print('DIFF',ext,'missing',miss,'extra',extra,'changed',ch,log,'top',[os.path.basename(t) for t in top],flush=True)
    shutil.rmtree(w)
print(prog,seed,'rounds',n,'bad',bad,'timeouts',to)
