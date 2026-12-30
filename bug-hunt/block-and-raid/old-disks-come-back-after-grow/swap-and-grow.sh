. $LAB/lib.sh
# RAID 1 moved to bigger disks, old disks still plugged in, then the boot commands of Ubuntu's own files. env: ORD, MD (mdadm binary), N2
MD=${MD:-mdadm}; dmesg -n 1; for i in 0 1; do nb nb$i 64 0 2>/dev/null; done; for i in 2 3; do nb nb$i 128 0 2>/dev/null; done; mkdir -p /mnt/a
yes | $MD --create /dev/md0 --level=1 -n2 --homehost=any /dev/nb0 /dev/nb1 >/dev/null 2>&1; $MD --wait /dev/md0; mkfs.ext4 -q /dev/md0; mount /dev/md0 /mnt/a
for i in $(seq 40); do echo "January $i" > /mnt/a/january-$i; done; echo "balance 100" > /mnt/a/ledger; sync
echo "== swap to bigger disks while in use"
for p in "0 2" "1 3"; do set -- $p; $MD /dev/md0 --add /dev/nb$2 --quiet; $MD /dev/md0 --replace /dev/nb$1 --with /dev/nb$2 2>&1; sleep 1; $MD --wait /dev/md0; $MD /dev/md0 --remove /dev/nb$1 2>&1; done
$MD --grow /dev/md0 --size=max 2>&1; $MD --wait /dev/md0; resize2fs /dev/md0 2>&1 | tail -1
for i in $(seq 40); do echo "June $i" > /mnt/a/june-$i; done; echo "balance 900" > /mnt/a/ledger; sync; grep -A1 md0 /proc/mdstat
echo "before the restart: $(ls /mnt/a | grep -c january) january files, $(ls /mnt/a | grep -c june) june files, $(cat /mnt/a/ledger), $(df -m /mnt/a | awk 'NR==2{print $2}') MB"
[ -n "$CONF" ] && { $MD --detail --scan > /tmp/conf; cat /tmp/conf; mount --bind /tmp/conf /etc/mdadm/mdadm.conf; }; umount /mnt/a; $MD --stop /dev/md0 2>&1
echo "== restart: what udev runs for each disk, in the order the disks show up"
want=; for i in ${ORD:-0 1 2 3}; do o=$($MD --incremental --export /dev/nb$i --offroot 2>&1); echo "nb$i: $(echo $o | tr '\n' ' ')"; case "$o" in *unsafe*) want=1;; esac; done
[ -n "$INITRD" ] && for k in 1 2 3; do echo "initramfs loop: $($MD -q --assemble --scan --no-degraded 2>&1; grep "^md" /proc/mdstat | tr "\n" " ")"; done
if [ -n "$want" ] && [ ! -e /sys/devices/virtual/block/md0/md/sync_action ]; then echo "== 30 seconds later, mdadm-last-resort"; $MD --run /dev/md0 2>&1; fi
grep -A1 "^md" /proc/mdstat; mount /dev/md0 /mnt/a 2>&1; echo "after the restart:  $(ls /mnt/a | grep -c january) january files, $(ls /mnt/a | grep -c june) june files, $(cat /mnt/a/ledger), $(df -m /mnt/a | awk 'NR==2{print $2}') MB"; dmesg | grep -iE "md0|EXT4-fs.*(err|warn)" | tail -5
if [ -n "$ADDBACK" ]; then echo "== the user writes on and puts the 'missing' disks back"; echo "July" > /mnt/a/july; sync; for i in 2 3; do $MD /dev/md0 --add /dev/nb$i 2>&1; done; sleep 2; $MD --wait /dev/md0; grep -A2 "^md" /proc/mdstat; for i in 0 1 2 3; do $MD -E /dev/nb$i | grep -E "Events|Array Size" | tr '\n' ' '; echo; done; python3 - <<'P'
import subprocess
def off(d): return int([l for l in subprocess.run(['mdadm','-E',d],stdout=subprocess.PIPE,text=True).stdout.splitlines() if 'Data Offset' in l][0].split()[3])*512
fs=[]
for d in ('/dev/nb1','/dev/nb2'): f=open(d,'rb'); f.seek(off(d)); fs.append(f)
n=x=0
while n<16128: a,b=(f.read(4096) for f in fs); n+=1; x+=a!=b
print(f'called up to date, but {x} of {n} blocks differ between the old disk and the new one')
P
umount /mnt/a; $MD --stop /dev/md0 2>&1; echo "== are June's files anywhere?"; for i in 2 3; do grep -a -c "June 1" /dev/nb$i; done; fi
