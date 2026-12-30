# Runs inside the small virtual machine, see run.sh.  Never run it on a machine with real disks.
# New lockless bitmap: B out, write 2, C rebuilds, write 3 on the healthy array, C out, B back.
BM=$(sed -n 's/.*bm=\([^ ]*\).*/\1/p' /proc/cmdline)
A=/dev/vda; B=/dev/vdb; C=/dev/vdc
st() { echo "--- $1"; sed -n '/^md0/,/^$/p' /proc/mdstat; }
bits() { [ -e /sys/block/md0/md/llbitmap/bits ] && { echo "bitmap states:"; cat /sys/block/md0/md/llbitmap/bits; }; }
idle() { while grep -Eq 'resync|recovery|reshape|check' /proc/mdstat; do sleep 1; done; sleep 1; }
put() { tr '\0' "$1" </dev/zero | dd of=/dev/md0 bs=64k count=16 seek=16 oflag=direct conv=notrunc iflag=fullblock 2>/dev/null; echo "wrote 1 MiB of $1 at 1 MiB"; }
what() { dd if=$1 bs=1M skip=$2 count=1 2>/dev/null | tr -d '\n' | head -c 1; echo; }

yes | mdadm --create /dev/md0 --run --level=1 --raid-devices=2 --metadata=1.2 --bitmap=$BM $A $B 2>&1
sleep 2; idle; st "created"; bits
put 1
sleep 1
echo "### B is taken out"
mdadm /dev/md0 --fail $B 2>&1; mdadm /dev/md0 --remove $B 2>&1
put 2
echo "### C takes its place"
mdadm /dev/md0 --add $C 2>&1; sleep 2; idle; st "C in"; 
echo "### wait for the bitmap to go clean"
sleep 38; bits
put 3; sleep 38; bits
mdadm -E $B | grep -E "Events|State"; mdadm -E $A | grep -E "Events|State"
echo "### C is taken out"
mdadm /dev/md0 --fail $C 2>&1; mdadm /dev/md0 --remove $C 2>&1
st "one disk"; bits
echo "### B comes back"
mdadm /dev/md0 --re-add $B 2>&1 || mdadm /dev/md0 --add $B 2>&1
sleep 2; idle; st "B back"; bits
echo "### only B is left"
mdadm /dev/md0 --fail $A 2>&1; st "only B"
echo 3 > /proc/sys/vm/drop_caches
echo "RESULT bitmap=$BM: the array should hold 3, it holds $(dd if=/dev/md0 bs=64k skip=16 count=1 iflag=direct 2>/dev/null | head -c 1)"
