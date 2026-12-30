# An LVM RAID volume with ext4 changes its stripes. Programs write and sync files. One more LVM command runs meanwhile.
. $LAB/lib.sh
[ -n "$FIX" ] && { echo Y > /sys/module/dm_raid/parameters/reread_fix; echo "trial fix $(cat /sys/module/dm_raid/parameters/reread_fix)"; }
for i in 0 1 2 3 4 5 6 7; do nb nb$i 160 0 2>/dev/null; done; dmesg -n 1
q() { l "$@" 2>&1 | grep -vE "NOT backed|default stripesize|created|WARNING|Run \"" | sed "s/^/   /"; }
q pvcreate -q /dev/nb[0-7] >/dev/null; q vgcreate -q vg /dev/nb[0-7] >/dev/null; q lvcreate -y -q ${MK:---type raid5 -i2} -L ${MB:-120}M -n x vg; dmsetup mknodes
pct() { l lvs --noheadings -o copy_percent vg/x | tr -d ' '; }; insync() { for i in $(seq 200); do [ "$(pct)" = 100.00 ] && break; sleep 0.2; done; }; insync
mkfs.ext4 -q /dev/mapper/vg-x; mkdir -p /mnt/m; mount /dev/mapper/vg-x /mnt/m; DB="python3 $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/db.py /mnt/m/db"; $DB fill; sync
echo ${SPD:-6000} > /proc/sys/dev/raid/speed_limit_max; echo 100 > /proc/sys/dev/raid/speed_limit_min
echo "$ ${CONV:=lvconvert -y -q --stripes 3 vg/x}"; q $CONV
$DB run & w=$!
sleep ${AT:-1.5}; echo "reshape at $(l lvs --noheadings -o copy_percent vg/x)%"
IFS=';'; for c in $CMD; do unset IFS; echo "$ $c"; case "$c" in lv*) q $c;; *) $c;; esac; IFS=';'; done; unset IFS
sleep ${KEEPW:-1}; touch /tmp/stop; wait $w; echo 900000 > /proc/sys/dev/raid/speed_limit_max; insync; sync; echo 3 > /proc/sys/vm/drop_caches; echo "reshape done"
$DB check
umount /mnt/m; fsck.ext4 -fn /dev/mapper/vg-x > /tmp/fsck 2>&1; echo "fsck exit $? ($(grep -c '? no' /tmp/fsck) questions)"; dmesg | grep -E "md: |dm-raid|reshape position|too small" | sed 's/^/   /' | tail -8
