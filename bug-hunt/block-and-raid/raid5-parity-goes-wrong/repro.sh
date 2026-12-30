# RAID 5 of 5 emulated disks. ORDER=after: skip_copy turned on under a mounted file system. Set ORDER, FS, N, LV, FIX in the first lines.
export ORDER=${ORDER:-after}
. $LAB/lib.sh; HOT=${HOT:-$LAB/hot}
[ -n "$FIX" ] && { P=/sys/module/raid456/parameters/skip_copy_fix; [ -f $P ] || P=/sys/module/raid5/parameters/skip_copy_fix; echo Y > $P; echo "fix $(cat $P)"; }
N=${N:-5}; for i in $(seq 0 $((N-1))); do nb nb$i 128 0 2>/dev/null; echo "0 $(blockdev --getsz /dev/nb$i) delay /dev/nb$i 0 0 /dev/nb$i 0 ${DLY:-2}" | dmsetup create d$i; done; dmsetup mknodes; L=$(for i in $(seq 0 $((N-1))); do echo /dev/mapper/d$i; done)
mdadm -C /dev/md0 -l ${LV:-5} -n $N --assume-clean -e 1.2 --run $L 2>&1 | tail -1
S=/sys/block/md0/md; cat $S/rmw_level $S/skip_copy
[ "$ORDER" = before ] && echo 1 > $S/skip_copy
mkdir -p /mnt/m; case ${FS:-ext4} in ext4) mkfs.ext4 -q /dev/md0;; xfs) mkfs.xfs -q /dev/md0;; btrfs) mkfs.btrfs -q /dev/md0;; raw) ;; esac
if [ "$FS" = raw ]; then F=/dev/md0; else mount /dev/md0 /mnt/m || exit 1; [ "$FS" = btrfs ] && { touch /mnt/m/f; chattr +C /mnt/m/f; umount /mnt/m; mount /dev/md0 /mnt/m; }; F=/mnt/m/f; fi
# make every stripe consistent first
echo repair > $S/sync_action; mdadm --wait /dev/md0 >/dev/null 2>&1; while [ $(cat $S/sync_action) != idle ]; do sleep 0.1; done
$HOT $F 64 0 fill; sync
[ "$ORDER" = after ] && echo 1 > $S/skip_copy
echo "fs ${FS:-ext4} order ${ORDER:-never}: skip_copy $(cat $S/skip_copy), queue stable_writes $(cat /sys/block/md0/queue/stable_writes)"
$HOT $F 64 ${SECS:-8} run; sync
echo check > $S/sync_action; while [ $(cat $S/sync_action) != idle ]; do sleep 0.1; done; echo "mismatch_cnt $(cat $S/mismatch_cnt)"
echo 3 > /proc/sys/vm/drop_caches; echo -n "all disks: "; $HOT $F 64 0 check
[ "$FS" = raw ] || umount /mnt/m; mdadm --stop /dev/md0 >/dev/null 2>&1
for x in ${LOSE:-0 1 2}; do A=$(for i in $(seq 0 $((N-1))); do [ $i = $x ] && echo missing || echo /dev/mapper/d$i; done); mdadm -C /dev/md0 -l ${LV:-5} -n $N --assume-clean -e 1.2 --run $A >/dev/null 2>&1; [ "$FS" = raw ] || mount -o ro /dev/md0 /mnt/m; echo -n "without disk $x: "; $HOT $F 64 0 check; [ "$FS" = raw ] || umount /mnt/m; mdadm --stop /dev/md0 >/dev/null 2>&1; done
