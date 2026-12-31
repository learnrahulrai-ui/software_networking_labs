# ksmbd.sh FOLDER    the SMB server inside the kernel, one share, only for this machine
busybox ifconfig lo 127.0.0.1 up; S=/tmp/ksmbd; mkdir -p $S; N=${KSMBD_SBIN:-/usr/sbin}
printf '[global]\n\tnetbios name = T\n\tserver string = T\n\ttcp port = 445\n[share]\n\tpath = %s\n\tread only = no\n\tvalid users = root\n' "$1" > $S/ksmbd.conf
$N/ksmbd.adduser -a -p secret -P $S/ksmbdpwd.db -C $S/ksmbd.conf root; $N/ksmbd.mountd -C $S/ksmbd.conf -P $S/ksmbdpwd.db -n1 > /tmp/ksmbd/log 2>&1 & sleep 3
