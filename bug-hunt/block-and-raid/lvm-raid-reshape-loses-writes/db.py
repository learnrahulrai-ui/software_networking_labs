# db.py FILE run|check : a small "database": 90 MB file, random 4 KB pages, each write synced, each page carries its number and version
import os,sys,random,struct,threading,pickle,mmap
F,mode=sys.argv[1:3]; P=4096; n=90*256; S='/tmp/db.state'
def page(i,v): return struct.pack('<QQ',i,v)*256
if mode=='fill':
    with open(F,'wb') as f:
        for i in range(n): f.write(page(i,0))
        f.flush(); os.fsync(f.fileno())
elif mode=='run':
    fd=os.open(F,os.O_RDWR|os.O_DSYNC); ver={}; stop=lambda: os.path.exists('/tmp/stop')
    def w(k):
        r=random.Random(k)
        while not stop():
            for _ in range(50):
                i=r.randrange(n//4)*4+k; v=ver.get(i,0)+1; os.pwrite(fd,page(i,v),i*P); ver[i]=v
    t=[threading.Thread(target=w,args=(k,)) for k in range(4)]; [x.start() for x in t]; [x.join() for x in t]; pickle.dump(ver,open(S,'wb')); print('  ',sum(ver.values()),'synced page writes')
else:
    ver=pickle.load(open(S,'rb')); fd=os.open(F,os.O_RDONLY); old=other=junk=0
    for i in range(n):
        d=os.pread(fd,P,i*P); a,v=struct.unpack('<QQ',d[:16]); want=ver.get(i,0)
        if d==page(i,want): continue
        if a!=i: other+=1
        elif d==page(i,v): old+=1
        else: junk+=1
    print(f'database pages: {n}, damaged: {old+other+junk} (old version {old}, page of somebody else {other}, junk {junk})')
