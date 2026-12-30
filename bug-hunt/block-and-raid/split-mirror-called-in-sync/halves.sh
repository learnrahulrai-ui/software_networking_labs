. $LAB/lib.sh
# a mirror whose halves were used one at a time. env: BM=none|internal BB=boots of B alone, AA=boots of A alone, HOW=add|re-add|inc
[ -n "$FIX" ] && echo Y > /sys/module/md_mod/parameters/split_fix
MD=${MD:-mdadm}; dmesg -n 1; for i in 0 1; do nb nb$i ${SZ:-128} 0 2>/dev/null; done; mkdir -p /mnt/a
yes | $MD --create /dev/md0 --level=${LV:-1} -n2 --homehost=any --bitmap=${BM:-none} /dev/nb0 /dev/nb1 >/dev/null 2>&1; $MD --wait /dev/md0; mkfs.ext4 -q /dev/md0; mount /dev/md0 /mnt/a
for i in $(seq 200); do head -c 60000 /dev/zero | tr '\0' 'j' > /mnt/a/january-$i; done; sync; umount /mnt/a; $MD --stop /dev/md0 2>/dev/null
only() { $MD --incremental --offroot /dev/$1 >/dev/null 2>&1; $MD --run /dev/md0 >/dev/null 2>&1; mount /dev/md0 /mnt/a; }
ev() { for i in 0 1; do $MD -E /dev/nb$i | awk '/Events/{printf "nb'$i' events %s  ", $3}'; done; echo; }
for b in $(seq ${BB:-3}); do only nb1; for i in $(seq 30); do head -c 60000 /dev/zero | tr '\0' 'B' > /mnt/a/on-B-$b-$i; done; for i in $(seq $((b*20)) $((b*20+15))); do echo "changed on B $b" > /mnt/a/january-$i; done; sync; umount /mnt/a; $MD --stop /dev/md0 2>/dev/null; done
for b in $(seq ${AA:-1}); do [ $b -gt 1 ] && { umount /mnt/a; $MD --stop /dev/md0 2>/dev/null; }; only nb0; for i in $(seq 30); do head -c 60000 /dev/zero | tr '\0' 'A' > /mnt/a/on-A-$b-$i; done; sync; done
echo "running on A alone:"; grep -A1 "^md" /proc/mdstat; ev; ls /mnt/a | sed 's/-.*[0-9]$//; s/-[0-9]*$//' | sort | uniq -c | tr '\n' ' '; echo
echo "== disk B comes back: ${HOW:-add}"; case ${HOW:-add} in add) $MD /dev/md0 --add /dev/nb1 2>&1;; re-add) $MD /dev/md0 --re-add /dev/nb1 2>&1;; inc) $MD --incremental --export --offroot /dev/nb1 2>&1; $MD /dev/md0 --add /dev/nb1 2>&1;; boot) umount /mnt/a; $MD --stop /dev/md0 2>/dev/null; ev; for i in ${ORD:-0 1}; do $MD --incremental --offroot /dev/nb$i 2>&1; done; $MD --run /dev/md0 2>&1; mount /dev/md0 /mnt/a;; esac
sleep 1; $MD --wait /dev/md0; grep -A1 "^md" /proc/mdstat; dmesg | grep -iE "recover|resync" | tail -3; sync
python3 - <<'P'
import os,subprocess
o=int([l for l in subprocess.run(['mdadm','-E','/dev/nb0'],stdout=subprocess.PIPE,text=True).stdout.splitlines() if 'Data Offset' in l][0].split()[3])*512
a,b=(open(f'/dev/nb{i}','rb') for i in (0,1)); n=d=0
for f in (a,b): f.seek(o)
while 1:
    x,y=a.read(4096),b.read(4096)
    if len(x)<4096: break
    n+=1; d+=x!=y
print(f'the two halves differ in {d} of {n} blocks')
P
umount /mnt/a; echo 3 > /proc/sys/vm/drop_caches; fsck.ext4 -fn /dev/md0 > /tmp/fsck 2>&1; echo "fsck: $(grep -cE "\? no|wrong|incorrect|differences|unattached" /tmp/fsck) complaints"; grep -vE "^Pass|^$|^e2fsck" /tmp/fsck | head -3
mount /dev/md0 /mnt/a 2>&1; python3 - <<'P'
import os,concurrent.futures as c,glob
fs=sorted(glob.glob('/mnt/a/on-A-*')+glob.glob('/mnt/a/january-*')); w={}
def r(f):
    try: d=open(f,'rb').read()
    except Exception as e: return f,'error'
    k=os.path.basename(f)[:3]; good=(set(d)<=set(b'A') and len(d)==60000) if k=='on-' else (set(d)<=set(b'j') and len(d)==60000)
    return f,None if good else 'wrong'
for turn in range(4):
    open('/proc/sys/vm/drop_caches','w').write('3')
    with c.ThreadPoolExecutor(16) as e:
        for f,x in e.map(r,fs):
            if x: w[f]=x
print(f"files that the running half never changed but that read wrong: {len([f for f in w if 'january' in f])} of 200; files written on it that read wrong: {len([f for f in w if 'on-A' in f])} of {len([f for f in fs if 'on-A' in f])}")
P
echo check > /sys/block/md0/md/sync_action; $MD --wait /dev/md0; echo "mismatch_cnt $(cat /sys/block/md0/md/mismatch_cnt)"
