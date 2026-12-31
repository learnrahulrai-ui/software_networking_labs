# samba.sh FOLDER    a Samba server with one share, only for this machine
busybox ifconfig lo 127.0.0.1 up; S=/tmp/samba; mkdir -p $S/private $S/lock $S/state $S/cache $S/pid $S/ncalrpc $S/log
cat > $S/smb.conf <<EOC
[global]
interfaces = 127.0.0.1
bind interfaces only = yes
smb ports = 445
private dir = $S/private
lock directory = $S/lock
state directory = $S/state
cache directory = $S/cache
pid directory = $S/pid
ncalrpc dir = $S/ncalrpc
log file = $S/log/log
disable spoolss = yes
load printers = no
rpc start on demand helpers = no
[share]
path = $1
read only = no
EOC
(echo secret; echo secret) | smbpasswd -c $S/smb.conf -s -a root; smbd -D -s $S/smb.conf; sleep 3
