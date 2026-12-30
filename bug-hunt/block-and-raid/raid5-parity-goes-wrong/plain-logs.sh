# ordinary programs: 4 shells append lines to logs, a small database file is updated, the system syncs every second
. $LAB/lib.sh; ORDER=${ORDER:-after}
N=5; for i in 0 1 2 3 4; do nb nb$i 128 0 2>/dev/null; if [ ${DLY:-0} -gt 0 ]; then echo "0 $(blockdev --getsz /dev/nb$i) delay /dev/nb$i 0 0 /dev/nb$i 0 $DLY" | dmsetup create d$i; dmsetup mknodes; L="$L /dev/mapper/d$i"; else L="$L /dev/nb$i"; fi; done
mdadm -C /dev/md0 -l 5 -n $N --assume-clean --run $L >/dev/null 2>&1; S=/sys/block/md0/md
[ "$ORDER" = before ] && echo 1 > $S/skip_copy; mkfs.ext4 -q /dev/md0; mkdir -p /mnt/m; mount /dev/md0 /mnt/m; [ "$ORDER" = after ] && echo 1 > $S/skip_copy
echo repair > $S/sync_action; while [ $(cat $S/sync_action) != idle ]; do sleep 0.1; done
python3 - <<'P' &
import os,time,threading
def log(n):
    f=open(f'/mnt/m/log{n}','a',buffering=1); i=0; e=time.time()+25
    while time.time()<e:
        f.write(f'{time.time()} worker {n} did step {i} without trouble\n'); i+=1
        if i%50==0: time.sleep(0.001)
t=[threading.Thread(target=log,args=(n,)) for n in range(4)]; [x.start() for x in t]; [x.join() for x in t]
P
for i in $(seq 25); do sleep 1; sync; done; wait; sync; ls -l /mnt/m | tail -4
echo check > $S/sync_action; while [ $(cat $S/sync_action) != idle ]; do sleep 0.1; done; echo "logs, order ${ORDER:-never}, delay ${DLY:-0}: mismatch_cnt $(cat $S/mismatch_cnt)"
