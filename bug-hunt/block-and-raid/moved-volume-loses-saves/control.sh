MODE=reload; . $LAB/lib.sh
# nba: disk without a volatile cache.  nbb: disk with one (power cut loses what was not flushed)
nb nba 300 0; nb nbb 300 200
l pvcreate -q /dev/nba /dev/nbb >/dev/null; l vgcreate -q vg /dev/nba /dev/nbb >/dev/null; l lvcreate -qy -n data -L 100M vg /dev/nba >/dev/null
K=$(printf 'ab%.0s' {1..64}); S=$(blockdev --getsz /dev/vg/data); T="0 $S crypt aes-xts-plain64 $K 0 /dev/vg/data 0"; echo "$T" | dmsetup create luks; dmsetup mknodes
show() { for d in /sys/block/dm-*; do echo "   $(cat $d/dm/name): $(cat $d/queue/write_cache)"; done; }
mkfs.ext4 -q /dev/mapper/luks; mkdir -p /mnt/a; mount /dev/mapper/luks /mnt/a; echo before; show
l pvmove -i1 /dev/nba /dev/nbb 2>&1 | tail -1; echo after move; show
[ "$MODE" = reload ] && { dmsetup suspend luks; echo "$T" | dmsetup load luks; dmsetup resume luks; echo "control: encrypted table loaded again"; show; }
sync; python3 -c "import os; f=os.open('/dev/nbb',os.O_RDWR); os.fsync(f)"; echo 'everything so far is on the disk itself'
fl(){ awk '{print "flushes seen by the disk: "$16}' /sys/block/nbb/stat; }; fl; for i in 1 2 3 4 5; do head -c 1M /dev/urandom > /mnt/a/f$i; sync /mnt/a/f$i; done; sync /mnt/a; cp /mnt/a/f* /tmp/
fl; echo "files written and synced"; powercut nbb
umount -l /mnt/a; sleep 0.5; dmsetup remove -f luks; dmsetup remove -f vg-data; dmsetup ls
l vgchange -ay vg 2>&1 | tail -3
echo "$T" | dmsetup create luks2; dmsetup mknodes; mount /dev/mapper/luks2 /mnt/a && { for i in 1 2 3 4 5; do cmp /tmp/f$i /mnt/a/f$i && echo "f$i same"; done; ls -la /mnt/a | head; }
