# crash.sh: build a stack on emulated disks with volatile caches, write with syncs, cut power, reassemble, check.
# env: STACK, KEEP (percent of unsynced pages that reach the media), SECS, ROUNDS, W (weights w,r,d,z,f)
. $LAB/lib.sh
V=$LAB/vfy; P=/sys/module/null_blk/parameters; echo ${KEEP:-50} > $P/cut_keep
DISKS="nba nbb nbc nbd"; for d in $DISKS; do nb $d ${SIZE:-128} 512 ${FUA:-0} 2>/dev/null; done
MDA="--run --assume-clean --metadata=1.2 --data-offset=2048"
up() { # $1 = create|assemble ; sets D
 case $STACK in
 raid1|raid10|raid5|raid6) n=4; [ $STACK = raid1 ] && n=2; L=$(echo /dev/nb{a,b,c,d} | cut -d' ' -f1-$n)
   if [ $1 = create ]; then yes | mdadm --create /dev/md0 --level=${STACK#raid} -n $n $MDA ${MDX:---bitmap=internal} $L; else mdadm --assemble --run --force /dev/md0 $L; fi; D=/dev/md0;;
 thin) if [ $1 = create ]; then l pvcreate -q /dev/nba /dev/nbb; l vgcreate -q vg /dev/nba /dev/nbb; l lvcreate -qy -Zn -T -L 100M -V 96M -n t vg/p; dsync; else l vgchange -ay vg; fi; D=/dev/vg/t;;
 cache|cachewt) if [ $1 = create ]; then l pvcreate -q /dev/nba /dev/nbb; l vgcreate -q vg /dev/nba /dev/nbb; l lvcreate -qy -Wn -n t -L 96M vg /dev/nba; l lvcreate -y --type cache-pool -n f -L ${CSIZE:-24M} --poolmetadatasize 8M --chunksize 64k vg /dev/nbb; m=writeback; [ $STACK = cachewt ] && m=writethrough; l lvconvert -y --type cache --cachepool vg/f --cachemode $m vg/t; dsync; else l vgchange -ay vg; fi; D=/dev/vg/t;;
 wcache) if [ $1 = create ]; then l pvcreate -q /dev/nba /dev/nbb; l vgcreate -q vg /dev/nba /dev/nbb; l lvcreate -qy -Wn -n t -L 96M vg /dev/nba; l lvcreate -qy -Wn -n f -L 24M vg /dev/nbb; l lvchange -an vg/f; l lvconvert -y --type writecache --cachevol f vg/t; dsync; else l vgchange -ay vg; fi; D=/dev/vg/t;;
 snap) if [ $1 = create ]; then l pvcreate -q /dev/nba /dev/nbb; l vgcreate -q vg /dev/nba /dev/nbb; l lvcreate -qy -Wn -n o -L 64M vg /dev/nba; l lvcreate -qy -s -n t -L 80M vg/o /dev/nbb; dsync; else l vgchange -ay vg; fi; D=/dev/vg/t;;
 lvraid1|lvraid5|lvraid6|lvraid10) if [ $1 = create ]; then l pvcreate -q /dev/nb{a,b,c,d}; l vgcreate -q vg /dev/nb{a,b,c,d}; x="-m1"; [ $STACK = lvraid5 ] && x="-i3"; [ $STACK = lvraid6 ] && x="-i2"; [ $STACK = lvraid10 ] && x="-m1 -i2"; l lvcreate -qy -Wn --type ${STACK#lv} $x -n t -L 96M vg; sleep 2; dsync; else l vgchange -ay vg; fi; D=/dev/vg/t;;
 integ) S=$(( $(blockdev --getsz /dev/nba) )); if [ $1 = create ]; then dd if=/dev/zero of=/dev/nba bs=4k count=1 oflag=direct 2>/dev/null; echo "0 8 integrity /dev/nba 0 4 ${IM:-J} 1 internal_hash:crc32c" | dmsetup create i0; dmsetup remove i0; dsync; fi; PS=$(python3 -c "import struct;d=open('/dev/nba','rb').read(64);print(struct.unpack('<Q',d[16:24])[0])"); echo "0 $PS integrity /dev/nba 0 4 ${IM:-J} 1 internal_hash:crc32c" | dmsetup create i0; dmsetup mknodes; D=/dev/mapper/i0; if [ $1 = create ] && [ -z "$NOWIPE" ]; then dd if=/dev/zero of=$D bs=1M oflag=direct 2>/dev/null; sync; fi; true;;
 clone) if [ $1 = create ]; then dsync; fi; echo "0 200000 clone /dev/nbc /dev/nba /dev/nbb 8" | dmsetup create c0; dmsetup mknodes; [ $1 = create ] || true; dmsetup message c0 0 enable_hydration; D=/dev/mapper/c0;;
 plain) D=/dev/nba;;
 esac; }
dsync() { python3 -c "
import os
for d in '$DISKS'.split(): f=os.open('/dev/'+d,os.O_RDWR); os.fsync(f); os.close(f)"; }
down() { case $STACK in raid*) mdadm --stop /dev/md0;; esac; for i in 1 2 3 4; do dmsetup remove_all -f; done; dmsetup ls; }
up create > /tmp/up.log 2>&1 || cat /tmp/up.log; [ -b $D ] || { cat /tmp/up.log; exit 1; }; dsync; echo "stack $STACK keep ${KEEP:-50}% on $D: $(blockdev --getsize64 $D) bytes, write cache $(cat /sys/block/$(basename $(readlink -f $D))/queue/write_cache)"
rc=0
for r in $(seq ${ROUNDS:-6}); do
 rm -f /tmp/stop; $V $D /tmp/state run 30 8 ${W:-50,10,0,0,3} ${MB:-32} $((r*7+${SEED:-1})) > /tmp/run.log 2>&1 & vp=$!
 [ -n "$HOOK" ] && ( . $HOOK ) &
 python3 -c "import time,random; random.seed($r+${SEED:-1}); time.sleep(${SECS:-2}*random.uniform(0.5,1.5))"
 echo 1 > $P/cut; wait $vp; dmesg -C >/dev/null; [ "$STACK" = plain ] || down > /tmp/down.log 2>&1
 for d in $DISKS; do echo 0 > /sys/kernel/config/nullb/$d/power; done; echo 0 > $P/cut; for d in $DISKS; do echo 1 > /sys/kernel/config/nullb/$d/power; done
 up assemble > /tmp/up.log 2>&1; [ -b $D ] || { echo "round $r: does not come back"; cat /tmp/up.log /tmp/down.log; dmesg | tail -20; exit 1; }
 [ -n "$SETTLE" ] && { mdadm --wait /dev/md0 2>/dev/null; sleep $SETTLE; }
 grep -q "bad=0" /tmp/run.log || { echo "round $r live:"; cat /tmp/run.log; }
 echo "round $r: $(tail -1 /tmp/run.log)"; ADOPT=1 $V $D /tmp/state check crash > /tmp/chk 2>&1 || rc=1; head -6 /tmp/chk; [ $(wc -l < /tmp/chk) -gt 6 ] && tail -1 /tmp/chk
 [ -n "$TWICE" ] && $V $D /tmp/state check | tail -3
done; echo "RESULT $STACK rc=$rc"
