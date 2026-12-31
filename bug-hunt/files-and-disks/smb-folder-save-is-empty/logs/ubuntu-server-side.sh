# host side: Samba on this machine, disk = one file, copy it the moment the client says SAVED
D=/tmp/smbtest; mkdir -p $D/b $D/b2; rm -f $D/disk; truncate -s 200M $D/disk; mkfs.ext4 -q -F $D/disk; L=$(losetup -f --show $D/disk); mount $L $D/b; mkdir $D/b/share; chmod 777 $D/b/share
S=/tmp/samba; rm -rf /tmp/samba; sed 's/smb ports = 445/smb ports = 10445/' samba.sh > $D/samba.sh; sh $D/samba.sh $D/b/share
(TMO=130 run.sh smbwrite -netdev user,id=n -device virtio-net-pci,netdev=n > $D/vm.log 2>&1 &)
for i in 1 2 3 4 5; do for k in $(seq 1 1200); do grep -aq "READY $i" $D/vm.log && break; sleep .05; done; sync -f $D/b; for k in $(seq 1 1200); do grep -aq "SAVED $i" $D/vm.log && break; sleep .02; done; cp --sparse=always $D/disk $D/after$i; done
pkill -F $S/pid/smbd.pid; sleep 1; umount $D/b; losetup -d $L
for i in 1 2 3 4 5; do l=$(losetup -f --show $D/after$i); mount $l $D/b2; echo "try $i: $(grep -a "SAVED $i" $D/vm.log | tr -d '\r'); server's disk: f$i=$(cat $D/b2/share/f$i), deleted g$i $([ -e $D/b2/share/g$i ] && echo still there || echo gone)"; umount $D/b2; losetup -d $l; done
