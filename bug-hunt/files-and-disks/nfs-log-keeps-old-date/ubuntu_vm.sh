# runs inside a small virtual machine with Ubuntu's kernel, busybox, GNU date tools and the NFS programs
K=$(uname -r); if [ -e /mod-$K/nfs.order ]; then for m in $(cat /mod-$K/nfs.order); do insmod /mod-$K/$m.ko; done 2>&1 | grep -v exists; else sh /tests/nfsmods 2>&1 | grep -v exists; fi; ln -sf busybox /bin/find; for a in ifconfig mv touch md5sum cut; do ln -sf busybox /bin/$a; done; ifconfig lo 127.0.0.1 up; D=/tmp/d; M=/tmp/m; mkdir -p $D $M; mount -t ext4 /dev/vda $D; S=$D/share; mkdir -p $S; chmod 777 $S
mkdir -p /var/lib/nfs/v4recovery /var/lib/nfs/sm; touch /var/lib/nfs/etab /var/lib/nfs/rmtab; : > /etc/exports; mount -t nfsd nfsd /proc/fs/nfsd; echo 10 > /proc/fs/nfsd/nfsv4leasetime; echo 10 > /proc/fs/nfsd/nfsv4gracetime
rpc.mountd -N 3 2>/dev/null; exportfs -i -o rw,sync,no_root_squash,no_subtree_check,insecure,fsid=0 127.0.0.1:$D; echo "+4 +4.1 +4.2" > /proc/fs/nfsd/versions; rpc.nfsd -N 3 --no-udp 4 2>&1; nfsmnt $M; sleep 12; ls $M/share; mount | grep nfs4 | cut -c1-150
states() { cat /proc/fs/nfsd/clients/*/states | sed 's/.*type: \([a-z]*\), access: \([a-z-]*\).*/\1:\2/' | tr '\n' ' '; }

for i in 1 2 3 4 5 6; do echo "last week" > $S/$i.log; touch -d "2026-12-01 00:00" $S/$i.log; done; ls $M/share > /dev/null; now() { grep -c today $S/$1.log; }
for i in 1 2 3 4 5 6; do (cd $M/share; k=0; while [ $k -lt 60 ]; do k=$((k+1)); echo "today $k"; sleep .2; done >> $i.log) & done; sleep 7; busybox sync; sleep 1
o=0; for i in 1 2 3; do [ -n "$(find $S/$i.log -mtime +7)" ] && o=$((o+1)); done; echo "RESULT $K $VERS: log in use, size $(stat -c %s $S/1.log), date on the server: $(stat -c %y $S/1.log | cut -c1-16), called older than 7 days: $o of 3"
for i in 4 5 6; do find $S/$i.log -mtime +7 -exec rm {} \;; done; g=0; for i in 4 5 6; do [ -e $S/$i.log ] || g=$((g+1)); done; echo "RESULT $K $VERS: after the clean-up on the server, logs in use that are gone: $g of 3"; wait; echo o > /proc/sysrq-trigger; sleep 3
