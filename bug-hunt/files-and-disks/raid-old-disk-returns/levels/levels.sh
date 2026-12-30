#!/bin/bash
# levels.sh LEVEL   inside the small kernel only.  Disks are files in its memory.
# One disk drops out, writes go on, a spare rebuilds half way and is taken out, restart, the first disk returns.
L=$1; case $L in 1) N=2;; 5) N=3;; 6) N=4;; 10) N=4;; esac
MDADM=/home/user/src/mdadm/mdadm; cd /tmp
for i in $(seq 0 $N); do truncate -s 130M d$i; D[$i]=$(losetup -f --show d$i); done
B=${D[1]}; S=${D[$N]}; ALL=("${D[@]:0:$N}")
idle() { while grep -Eq 'resync|recovery|reshape|check' /proc/mdstat; do sleep .3; done; sleep .5; }
$MDADM --create /dev/md0 --run --level=$L --raid-devices=$N --metadata=1.2 --bitmap=internal --bitmap-chunk=1M "${ALL[@]}" > /dev/null 2>&1
echo 200000 > /proc/sys/dev/raid/speed_limit_min; sleep 1; idle
tr '\0' 1 < /dev/zero | dd of=/dev/md0 bs=1M count=20 oflag=direct iflag=fullblock 2>/dev/null
$MDADM /dev/md0 --fail $B --remove $B > /dev/null 2>&1
tr '\0' 2 < /dev/zero | dd of=/dev/md0 bs=1M count=20 oflag=direct iflag=fullblock 2>/dev/null
echo 1000 > /proc/sys/dev/raid/speed_limit_min; echo 12000 > /proc/sys/dev/raid/speed_limit_max
$MDADM /dev/md0 --add $S > /dev/null 2>&1; sleep 6; grep -o "recovery = *[0-9.]*%" /proc/mdstat || grep -A2 md0 /proc/mdstat
$MDADM /dev/md0 --fail $S > /dev/null 2>&1; sleep 1; $MDADM /dev/md0 --remove $S > /dev/null 2>&1
$MDADM --stop /dev/md0 > /dev/null 2>&1
KEEP=(); for d in "${ALL[@]}"; do [ $d = $B ] || KEEP+=($d); done
$MDADM --assemble --run /dev/md0 "${KEEP[@]}" 2>&1 | tail -1
echo 200000 > /proc/sys/dev/raid/speed_limit_max; echo 200000 > /proc/sys/dev/raid/speed_limit_min
$MDADM /dev/md0 --re-add $B 2>&1; sleep .5; idle
grep "^md0\|blocks" /proc/mdstat
echo 3 > /proc/sys/vm/drop_caches
bad=$(dd if=/dev/md0 bs=1M count=20 iflag=direct 2>/dev/null | tr -d '2' | wc -c)
echo check > /sys/block/md0/md/sync_action; sleep .5; idle
echo "RESULT raid$L: $bad of $((20*1048576)) bytes read back wrong, mismatch_cnt $(cat /sys/block/md0/md/mismatch_cnt)"
