SLOWCACHE=0; . $LAB/lib.sh
# slow: big disk with an ordinary volatile write cache (200 MB). fast: small SSD that keeps everything it accepted.
nb nba 400 ${SLOWCACHE:-300}; nb nbc 60 0
l pvcreate -q /dev/nba /dev/nbc >/dev/null; l vgcreate -q vg /dev/nba /dev/nbc >/dev/null
l lvcreate -qy -Wn -n data -L 200M vg /dev/nba >/dev/null; l lvcreate -y --type cache-pool -n fast -L 24M --poolmetadatasize 8M --chunksize 64k vg /dev/nbc 2>&1 | tail -1
l lvconvert -y --type cache --cachepool vg/fast --cachemode writeback vg/data 2>&1 | tail -2
dmsetup table | grep cache
D=/dev/vg/data; dmsetup message vg-data 0 migration_threshold 204800
# region A: first 16 MB. Old version, then moved to the disk for good, then new version written and synced.
python3 - <<'P'
import os,mmap
fd=os.open('/dev/vg/data',os.O_RDWR|os.O_DIRECT); m=mmap.mmap(-1,65536)
def w(tag):
    for i in range(256): m[:]=(b'%s block %05d '%(tag,i)).ljust(32)*2048; os.pwrite(fd,m,i*65536)
w(b'OLD'); os.fsync(fd)
P
s() { dmsetup status vg-data | awk '{print "   demotions "$12" promotions "$13" dirty "$14" used "$7}'; }
s
python3 - <<'P'
import os,mmap
fd=os.open('/dev/vg/data',os.O_RDWR|os.O_DIRECT); m=mmap.mmap(-1,65536)
for i in range(256): m[:]=(b'%s block %05d '%(b'NEW',i)).ljust(32)*2048; os.pwrite(fd,m,i*65536)
os.fsync(fd); print('NEW written and synced: 256 blocks')
P
s
echo 'idle for 6 s'; sleep 6; s
for o in 40 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60; do fio --name=r --filename=$D --rw=randread --bs=64k --offset=${o}m --size=8m --direct=1 --ioengine=psync --time_based --runtime=7 --output=/dev/null --eta=never; s; done
s; awk '{print "   flushes at the slow disk: "$16}' /sys/block/nba/stat
powercut nba; powercut nbc
for d in $(dmsetup ls | awk '{print $1}' | grep -v '^No'); do :; done; dmsetup remove_all -f; dmsetup remove_all; dmsetup ls
l vgchange -ay vg 2>&1 | tail -2
python3 - <<'P'
import os,mmap,collections
fd=os.open('/dev/vg/data',os.O_RDONLY|os.O_DIRECT); m=mmap.mmap(-1,65536); c=collections.Counter()
for i in range(256): os.preadv(fd,[m],i*65536); b=bytes(m[:3]); c[b.decode() if b in(b'OLD',b'NEW') else 'other']+=1
print('after the power cut, 256 synced blocks read back as:',dict(c))
P
