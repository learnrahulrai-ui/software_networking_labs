# server.sh FOLDER    starts an NFS server for one folder, only for this machine. Use a throwaway virtual machine: it hides /var/lib/nfs.
N=${NFS_SBIN:-/usr/sbin}
ifconfig lo 127.0.0.1 up 2>/dev/null || busybox ifconfig lo 127.0.0.1 up
mount -t tmpfs nfslib /var/lib; mkdir -p /var/lib/nfs/v4recovery /var/lib/nfs/sm; touch /var/lib/nfs/etab /var/lib/nfs/rmtab
mount -t nfsd nfsd /proc/fs/nfsd; echo 10 > /proc/fs/nfsd/nfsv4leasetime; echo 10 > /proc/fs/nfsd/nfsv4gracetime
$N/rpc.mountd -N 3 2>/dev/null; $N/exportfs -i -o rw,sync,no_root_squash,no_subtree_check,insecure,fsid=0 "127.0.0.1:$1"
$N/rpc.nfsd -N 3 --no-udp 4
