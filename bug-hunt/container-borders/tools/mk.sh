#!/bin/bash
# build disk image from root/ : test machine
set -e
cd /home/user/vm
KV=6.8.0-163-generic
mkdir -p root/lib/modules root/opt/t
[ -d root/lib/modules/$KV ] || { cp -r kern/x/lib/modules/$KV root/lib/modules/; chroot root depmod $KV; }
cp /home/user/build/crun/crun root/usr/bin/crun-new
for l in $(ldd /home/user/build/crun/crun | awk '/=> \//{print $3}'); do cp -n $l root/lib/x86_64-linux-gnu/ 2>/dev/null || true; done
cp /usr/bin/busybox root/opt/busybox
rsync -a --delete t/ root/opt/t/ 2>/dev/null || cp -r t/. root/opt/t/
cat > root/etc/systemd/system/t.service <<U
[Unit]
Description=agent
[Service]
ExecStart=/bin/bash /opt/agent.sh
Restart=always
U
mkdir -p root/etc/systemd/system/multi-user.target.wants
ln -sf ../t.service root/etc/systemd/system/multi-user.target.wants/t.service
ln -sf /dev/null root/etc/systemd/system/systemd-networkd-wait-online.service
echo vm > root/etc/hostname
rm -f disk.img; truncate -s 1500M disk.img; mkfs.ext4 -q -d root disk.img
