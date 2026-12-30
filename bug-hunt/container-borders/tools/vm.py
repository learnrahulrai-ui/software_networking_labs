#!/usr/bin/env python3
"""vm.py start [img] | vm.py run 'script' [timeout] | vm.py put local remote | vm.py stop"""
import sys,os,socket,base64,subprocess,time
S='/tmp/vm.sock'
def talk(script,to):
    s=socket.socket(socket.AF_UNIX); s.settimeout(to); s.connect(S)
    s.sendall(base64.b64encode(script.encode())+b'\n'); buf=b''
    while b'==END==' not in buf:
        d=s.recv(65536)
        if not d: break
        buf+=d
    t=buf.split(b'==END==')[0].strip().split(b'\n')[-1]
    return base64.b64decode(t).decode(errors='replace')
a=sys.argv[1]
if a=='start':
    kern=os.environ.get('KERN','/home/user/vm/kern/x/boot/vmlinuz-6.8.0-163-generic'); img=os.environ.get('IMG','/home/user/vm/disk.img')
    if os.path.exists(S): os.unlink(S)
    subprocess.Popen(['qemu-system-x86_64','-M','q35','-cpu','max','-accel','tcg,thread=multi','-smp','3','-m','2500','-nographic','-no-reboot','-kernel',kern,'-append','root=/dev/vda rw console=ttyS0 quiet '+os.environ.get('EXTRA',''),'-drive','file=%s,if=virtio,format=raw'%img,'-serial','file:/tmp/ser0.log','-serial','unix:%s,server=on,wait=off'%S,'-monitor','none','-display','none']+os.environ.get('QARGS','').split(),stdin=subprocess.DEVNULL,stdout=open('/tmp/qemu.log','w'),stderr=subprocess.STDOUT,start_new_session=True)
    time.sleep(1); s=socket.socket(socket.AF_UNIX); s.connect(S); s.settimeout(100); b=b''; t=time.time()
    while b'READY' not in b: b+=s.recv(100)
    print('ready after %.0fs'%(time.time()-t))
elif a=='run': print(talk(sys.argv[2],float(sys.argv[3]) if len(sys.argv)>3 else 50),end='')
elif a=='put':
    d=base64.b64encode(open(sys.argv[2],'rb').read()).decode()
    for i in range(0,len(d),200000): talk("printf %%s '%s' %s /run/put.b64"%(d[i:i+100000],'>' if i==0 else '>>')+"; printf %%s '%s' >> /run/put.b64"%d[i+100000:i+200000],50)
    print(talk("base64 -d /run/put.b64 > %s; chmod +x %s; ls -la %s"%((sys.argv[3],)*3),50),end='')
elif a=='stop': 
    try: talk('systemctl --no-block poweroff -f',5)
    except Exception as e: pass
