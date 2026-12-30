. $LAB/lib.sh
# a disk image with an ext4 inside, used with direct I/O, while its btrfs is defragmented. env: FIX COW PASSES GAP LAT
dmesg -n 1; [ -n "$FIX" ] && echo Y > /sys/module/btrfs/parameters/defrag_dio_fix
d=/sys/kernel/config/nullb/nba; mkdir $d; echo 500 > $d/size; echo 1 > $d/memory_backed; echo 512 > $d/blocksize; echo 2 > $d/queue_mode; echo 2 > $d/irqmode; echo ${LAT:-100000} > $d/completion_nsec; echo 1 > $d/power
mkdir -p /mnt/a /mnt/vm; mkfs.btrfs -q /dev/nba; mount /dev/nba /mnt/a; touch /mnt/a/img; [ -z "$COW" ] && chattr +C /mnt/a/img; truncate -s 120M /mnt/a/img
losetup --direct-io=on /dev/loop0 /mnt/a/img; mkfs.ext4 -q /dev/loop0; mount /dev/loop0 /mnt/vm
python3 - <<'P' &
import os,time,random
R=random.Random(int(os.environ.get('S','1'))); T=time.time(); ok=0; os.makedirs('/mnt/vm/d',exist_ok=True); err=None
f=os.open('/mnt/vm/db',os.O_RDWR|os.O_CREAT); os.ftruncate(f,40<<20)
while time.time()-T<40 and not os.path.exists('/tmp/stop'):
    try:
        for k in range(8): os.pwrite(f,os.urandom(8192),R.randrange(5000)*8192)
        os.fsync(f); ok+=1
        n=f'/mnt/vm/d/f{ok%50}'; g=os.open(n,os.O_WRONLY|os.O_CREAT|os.O_TRUNC); os.write(g,b'x'*5000); os.fsync(g); os.close(g)
    except OSError as e: err=e; break
print('saves that worked',ok,'then',err,'after %.1f s'%(time.time()-T)); open('/tmp/done','w').write('1')
try: open('/mnt/vm/new','w').write('hi'); print('new file: ok')
except OSError as e: print('new file:',e)
P
sleep 3; n=0; for i in $(seq ${PASSES:-30}); do [ -e /tmp/done ] && break; btrfs filesystem defragment ${CL:--r} /mnt/a >/dev/null; n=$i; sleep ${GAP:-0.5}; done; echo "defrag passes $n"; touch /tmp/stop; wait
grep loop0 /proc/mounts; dmesg | grep -iE "Page cache inv|File:|EXT4-fs|loop0|I/O error|JBD2|Aborting" | cut -c1-150 | head -14
