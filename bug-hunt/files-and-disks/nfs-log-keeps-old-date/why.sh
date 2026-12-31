export NFS_SBIN=/usr/sbin
D=/tmp/d; M=/tmp/m; mkdir -p $D $M; truncate -s 300M /tmp/disk; mkfs.ext4 -q -F /tmp/disk; mount -o loop /tmp/disk $D; S=$D/share; mkdir $S; chmod 777 $S
echo N > /sys/module/nfs/parameters/localio_enabled; sh ../nfs-on-btrfs-nobody-saves/server.sh $D
# files that were there before, never touched by the client
for i in 1 2 3 4 5 6; do head -c 80000 /dev/zero > $S/e$i; done; touch -d "1 hour ago" $S/e*
for i in 1 2 3 4 5; do mount -i -t nfs4 -o vers=4.2,addr=127.0.0.1,clientaddr=127.0.0.1 127.0.0.1:/ $M && break; sleep 1; done; sleep 12; ls $M/share
states() { cat /proc/fs/nfsd/clients/*/states | grep type | sed 's/.*type: \([a-z]*\), access: \([a-z-]*\).*/\1:\2/' | tr '\n' ' '; }
t() { n=$(date +%s); echo "RESULT $1: date on the server $((n - $(stat -c %Y $S/$2))) s old, states $(states)"; }
cat > /tmp/o.py <<'E'
import os, sys, time
f = os.open(sys.argv[1], eval(sys.argv[2]), 0o666); open('/tmp/opened', 'w').close(); time.sleep(1)
for k in range(8): os.pwrite(f, bytes([65 + k]) * 4096, 4096 * k); os.fsync(f); time.sleep(.5)
time.sleep(2); os.close(f)
E
k=0; for fl in "os.O_RDWR" "os.O_WRONLY" "os.O_RDWR|os.O_CREAT" "os.O_WRONLY|os.O_APPEND" "os.O_RDWR|os.O_TRUNC"; do k=$((k+1)); python3 /tmp/o.py $M/share/e$k "$fl" & sleep .7; t "existing file, $fl, before the first write" e$k; sleep 3; t "   after writes" e$k; wait; t "   closed" e$k; done
