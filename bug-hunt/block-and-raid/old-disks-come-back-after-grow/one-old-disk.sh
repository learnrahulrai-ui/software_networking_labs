. $LAB/lib.sh
# one disk was swapped long ago and left in the box; later the array gets one more disk. LV=1: 2 to 3 mirrors. LV=5: 3 to 4 disks
MD=${MD:-mdadm}; LV=${LV:-1}; dmesg -n 1; for i in 0 1 2 3 4; do nb nb$i 64 0 2>/dev/null; done; mkdir -p /mnt/a; n=2; [ $LV = 5 ] && n=3
D=$(for i in $(seq 0 $((n-1))); do echo /dev/nb$i; done); yes | $MD --create /dev/md0 --level=$LV -n$n --homehost=any $D >/dev/null 2>&1; $MD --wait /dev/md0; mkfs.ext4 -q /dev/md0; mount /dev/md0 /mnt/a
for i in $(seq 40); do echo "January $i" > /mnt/a/january-$i; done; sync
echo "== disk nb0 is swapped for nb3 and stays plugged in"; $MD /dev/md0 --add /dev/nb3 --quiet; $MD /dev/md0 --replace /dev/nb0 --with /dev/nb3 2>&1; sleep 1; $MD --wait /dev/md0; $MD /dev/md0 --remove /dev/nb0 2>&1
for i in $(seq 40); do echo "March $i" > /mnt/a/march-$i; done; sync
echo "== later: one more disk"; $MD /dev/md0 --add /dev/nb4 --quiet; $MD --grow /dev/md0 -n $((n+1)) 2>&1 | tail -1; sleep 1; $MD --wait /dev/md0; for i in $(seq 40); do echo "June $i" > /mnt/a/june-$i; done; sync; grep -A1 md0 /proc/mdstat
c() { echo "$1 $(ls /mnt/a | grep -c january) january files, $(ls /mnt/a | grep -c march) march files, $(ls /mnt/a | grep -c june) june files"; }; c "before the restart:"; [ -n "$CONF" ] && { $MD --detail --scan > /tmp/conf; cat /tmp/conf; mount --bind /tmp/conf /etc/mdadm/mdadm.conf; }; umount /mnt/a; $MD --stop /dev/md0 2>&1
want=; for i in ${ORD:-0 1 2 3 4}; do o=$($MD --incremental --export /dev/nb$i --offroot 2>&1); echo "nb$i: $(echo $o | tr '\n' ' ')"; case "$o" in *unsafe*) want=1;; esac; done
[ -n "$INITRD" ] && for k in 1 2 3; do echo "initramfs loop: $($MD -q --assemble --scan --no-degraded 2>&1; grep "^md" /proc/mdstat | tr "\n" " ")"; done
if [ -n "$want" ] && [ ! -e /sys/devices/virtual/block/md0/md/sync_action ]; then echo "== 30 seconds later, mdadm-last-resort"; $MD --run /dev/md0 2>&1; fi
grep -A1 "^md" /proc/mdstat; mount /dev/md0 /mnt/a 2>&1; c "after the restart: "
