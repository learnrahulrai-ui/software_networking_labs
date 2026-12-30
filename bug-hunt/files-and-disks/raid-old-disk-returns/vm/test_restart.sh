# Runs inside the small virtual machine, see run.sh.  Never run it on a machine with real disks.
# B drops out, writes go on, spare C rebuilds half way and is taken out,
# the machine restarts with only A, then B is plugged back.  The array is busy all the time.
BM=$(sed -n 's/.*bm=\([^ ]*\).*/\1/p' /proc/cmdline)
A=/dev/vda; B=/dev/vdb; C=/dev/vdc
now() { cut -d' ' -f1 /proc/uptime; }
st() { echo "--- $(now) $1"; sed -n '/^md0/,/^$/p' /proc/mdstat; }
idle() { while grep -Eq 'resync|recovery|reshape|check' /proc/mdstat; do sleep 1; done; sleep 1; }
put() { tr '\0' "$1" </dev/zero | dd of=/dev/md0 bs=64k count=16 seek=$2 oflag=direct conv=notrunc iflag=fullblock 2>/dev/null; echo "$(now) wrote 1 MiB of $1 at $(($2/16)) MiB"; }

mdadm --create /dev/md0 --run --level=1 --raid-devices=2 --metadata=1.2 --bitmap=$BM --bitmap-chunk=1M $A $B 2>&1 </dev/null ||
yes | mdadm --create /dev/md0 --run --level=1 --raid-devices=2 --metadata=1.2 --bitmap=$BM $A $B 2>&1
sleep 2; idle; st created
put 1 32
echo "### $(now) B drops out"
mdadm /dev/md0 --fail $B 2>&1; mdadm /dev/md0 --remove $B 2>&1
put 2 32
# the machine stays busy: one small write a second at 100 MiB until the end
( while :; do echo x | dd of=/dev/md0 bs=4k count=1 seek=25600 oflag=direct conv=notrunc,sync 2>/dev/null; sleep 1; done ) &
W=$!
echo "### $(now) spare C starts to rebuild"
echo 8000 > /proc/sys/dev/raid/speed_limit_max; echo 1000 > /proc/sys/dev/raid/speed_limit_min
mdadm /dev/md0 --add $C 2>&1
sleep 8; st "rebuilding"
echo "### $(now) C is taken out half way"
mdadm /dev/md0 --fail $C 2>&1; sleep 1; mdadm /dev/md0 --remove $C 2>&1
echo 200000 > /proc/sys/dev/raid/speed_limit_max
kill $W; wait $W 2>/dev/null; echo "### $(now) machine is restarted with only A in it"; mdadm --stop /dev/md0 2>&1; mdadm --assemble --run /dev/md0 $A 2>&1
( while :; do echo x | dd of=/dev/md0 bs=4k count=1 seek=25600 oflag=direct conv=notrunc,sync 2>/dev/null; sleep 1; done ) &
W=$!; sleep 2; st "after restart"
echo "### $(now) B is plugged back"
mdadm -X $A 2>/dev/null | grep -i "events\|dirty"; mdadm -E $B | grep Events
mdadm /dev/md0 --re-add $B 2>&1 || mdadm /dev/md0 --add $B 2>&1
sleep 1; idle; st "B back"
kill $W; wait $W 2>/dev/null
echo 3 > /proc/sys/vm/drop_caches
O=$(mdadm -E $A | sed -n 's/.*Data Offset : \([0-9]*\) sectors/\1/p')
echo "disk A holds $(dd if=$A bs=512 skip=$((O+4096)) count=1 iflag=direct 2>/dev/null | head -c1), disk B holds $(dd if=$B bs=512 skip=$((O+4096)) count=1 iflag=direct 2>/dev/null | head -c1)"
echo check > /sys/block/md0/md/sync_action; sleep 1; idle; echo "mismatch count: $(cat /sys/block/md0/md/mismatch_cnt)"
mdadm /dev/md0 --fail $A 2>&1; st "only B"
echo "RESULT bitmap=$BM: the array should hold 2, it holds $(dd if=/dev/md0 bs=64k skip=32 count=1 iflag=direct 2>/dev/null | head -c 1)"
