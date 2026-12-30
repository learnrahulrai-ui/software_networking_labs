. $LAB/lib.sh
[ -n "$FIX" ] && { echo Y > /sys/module/raid10/parameters/reshape_fix; echo "fix $(cat /sys/module/raid10/parameters/reshape_fix)"; }
for i in 0 1 2 3 4; do nb nb$i ${DS:-64} 0 2>/dev/null; done
S=/sys/block/md0/md; mdadm -C /dev/md0 -l ${LV:-10} -n 4 -c ${CH:-64} -b ${BM:-internal} ${SIZ---size=40960} --assume-clean --run /dev/nb0 /dev/nb1 /dev/nb2 /dev/nb3 >/dev/null 2>&1
python3 -c "
import struct
f=open('/dev/md0','r+b',buffering=0); n=f.seek(0,2)//4096; f.seek(0)
f.write(b''.join(struct.pack('<Q',i+1)*512 for i in range(n)))"; sync
chk() { echo 3 > /proc/sys/vm/drop_caches; python3 -c "
import struct,os
f=os.open('/dev/md0',os.O_RDONLY); bad=[]
for i in range(20480):
    v=struct.unpack('<Q',os.pread(f,8,i*4096))[0]
    if v!=i+1: bad.append((i,v-1))
print('$1: 20480 blocks, wrong',len(bad),bad[:3])"; }
chk before
mdadm /dev/md0 --add /dev/nb4 >/dev/null 2>&1; echo 1000 > $S/sync_speed_min; echo ${RS:-8000} > $S/sync_speed_max
mdadm --grow /dev/md0 -n 5 --backup-file=/tmp/bk 2>&1
for k in $(seq ${CUTS:-3}); do sleep ${GAP:-1.5}; echo "pos $(cat $S/reshape_position) action $(cat $S/sync_action) completed $(cat $S/sync_completed)"; case ${HOW:-idle} in idle) echo idle > $S/sync_action;; frozen) echo frozen > $S/sync_action; sleep 0.2; echo "frozen: pos $(cat $S/reshape_position) $(cat $S/sync_action)"; echo reshape > $S/sync_action; cat $S/sync_action;; fail) mdadm /dev/md0 --fail /dev/nb1 >/dev/null 2>&1;; stop) mdadm --stop /dev/md0 2>&1; mdadm --assemble /dev/md0 /dev/nb[0-4] --backup-file=/tmp/bk 2>&1; echo ${RS:-8000} > $S/sync_speed_max;; pause) echo frozen > $S/sync_action; sleep 0.3; echo "offsets $(cat $S/dev-nb0/offset) $(cat $S/dev-nb0/new_offset)"; echo "paused: pos $(cat $S/reshape_position) $(cat $S/sync_action)"; chk paused; [ -n "$WR" ] && { python3 -c "
import struct
f=open('/dev/md0','r+b',buffering=0); f.write(b''.join(struct.pack('<Q',i+1)*512 for i in range(256)))"; sync; echo 'same first 1 MB written again while paused'; }; echo reshape > $S/sync_action;; ro) mdadm --stop /dev/md0 >/dev/null 2>&1; mdadm --assemble --readonly /dev/md0 /dev/nb[0-4] 2>&1; echo "read-only: $(cat $S/array_state) $(cat $S/sync_action) $(cat $S/reshape_position)"; sleep 0.5; chk readonly; mdadm --readwrite /dev/md0; echo ${RS:-8000} > $S/sync_speed_max;; auto) echo 1 > /sys/module/md_mod/parameters/start_ro; mdadm --stop /dev/md0 2>&1; for i in 0 1 2 3 4; do mdadm -I /dev/nb$i 2>&1; done; echo "after restart: $(cat $S/array_state) $(cat $S/sync_action) $(cat $S/reshape_position)"; sleep 0.5; chk autoread; echo "$(cat $S/array_state) $(cat $S/sync_action)";; none) ;; esac; sleep 0.1; echo "   after: pos $(cat $S/reshape_position) action $(cat $S/sync_action) completed $(cat $S/sync_completed)"; done
chk during
echo 400000 > $S/sync_speed_max; echo 200000 > $S/sync_speed_min; for i in $(seq 100); do [ "$(cat $S/reshape_position)" = none ] && [ "$(cat $S/sync_action)" = idle ] && break; sleep 0.2; done; cat $S/sync_action $S/reshape_position; chk end
dmesg | grep -E "WARN|BUG|md0" | tail -8
