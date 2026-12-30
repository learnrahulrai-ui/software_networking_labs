. $LAB/lib.sh
# planned handover of an NVMe disk between two targets' ports. env: MID=inaccessible|change GAP=seconds
dmesg -n 1; [ -n "$OLD" ] && { echo Y > /sys/module/nvme_core/parameters/ana_wait; echo "rule from before Oct 2026: $(cat /sys/module/nvme_core/parameters/ana_wait)"; }; nb nba 128 0 2>/dev/null; C=/sys/kernel/config/nvmet; S=$C/subsystems/s1; mkdir $S; echo 1 > $S/attr_allow_any_host; mkdir $S/namespaces/1; echo /dev/nba > $S/namespaces/1/device_path; echo 1 > $S/namespaces/1/enable
for i in 1 2; do p=$C/ports/$i; mkdir $p; echo loop > $p/addr_trtype; echo p$i > $p/addr_traddr; ln -s $S $p/subsystems/s1; done; echo inaccessible > $C/ports/2/ana_groups/1/ana_state
H=11111111-2222-3333-4444-555555555555; for i in 1 2; do python3 -c "f=open('/dev/nvme-fabrics','r+b',buffering=0); f.write(b'nqn=s1,transport=loop,hostnqn=nqn.2014-08.org.nvmexpress:uuid:$H,hostid=$H,traddr=p$i')"; done; sleep 1; mkdir -p /mnt/a; mkfs.ext4 -q /dev/nvme0n1; mount /dev/nvme0n1 /mnt/a
python3 - <<'P' &
import os,time
t=time.time(); n=0; e=None
while time.time()-t<8:
    try:
        f=os.open(f'/mnt/a/f{n%50}',os.O_CREAT|os.O_WRONLY); os.write(f,b'x'*8192); os.fsync(f); os.close(f); n+=1
    except OSError as x: e=x; break
print('saves that worked',n,'then',e,'after %.1f s'%(time.time()-t))
P
sleep 2; echo "== handover: port 1 off, ${GAP:-0.5} s later port 2 on"; echo ${MID:-inaccessible} > $C/ports/1/ana_groups/1/ana_state; sleep ${GAP:-0.5}; echo optimized > $C/ports/2/ana_groups/1/ana_state; wait; grep nvme /proc/mounts; dmesg | grep -iE "available path|remount|abort" | sort -u -k3 | head -4 | cut -c1-140
