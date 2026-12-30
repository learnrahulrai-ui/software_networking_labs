#!/bin/bash
# Builds image.cpio.gz next to this file: busybox + mdadm + the tests.
# needs: busybox (static), mdadm, cpio, gzip.  Changes nothing outside this folder.
# optional: RAID1_KO=/path/raid1.ko when raid1 is a module in your kernel
set -e
cd "$(dirname "$0")"
MDADM=${MDADM:-$(command -v mdadm)}
rm -rf ./image; mkdir -p image/{bin,sbin,proc,sys,dev,run,tmp,tests,lib64,lib/x86_64-linux-gnu}
cp -L "$(command -v busybox)" image/bin/busybox
for a in sh mount cat echo dd sleep mkdir dmesg poweroff sync grep sed head tr cut ls blockdev insmod uname kill yes; do ln -sf busybox image/bin/$a; done
cp -L "$MDADM" image/sbin/mdadm
ldd "$MDADM" | grep -o '/[^ ]*' | while read -r l; do cp -Lu "$l" image/lib/x86_64-linux-gnu/; done
cp -L /lib64/ld-linux-x86-64.so.2 image/lib64/
if [ -n "$RAID1_KO" ]; then cp "$RAID1_KO" image/raid1.ko; fi
cp test_*.sh image/tests/
cat > image/init <<'EOI'
#!/bin/sh
export PATH=/bin:/sbin LD_LIBRARY_PATH=/lib/x86_64-linux-gnu
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t devtmpfs dev /dev
mount -t tmpfs tmp /tmp; mount -t tmpfs run /run; mkdir -p /run/mdadm
[ -e /raid1.ko ] && insmod /raid1.ko
T=$(sed -n 's/.*t=\([^ ]*\).*/\1/p' /proc/cmdline)
echo "=== kernel $(uname -r), $T"
sh /tests/$T
echo "=== end"
poweroff -f
EOI
chmod +x image/init
(cd image && find . | cpio -o -H newc --quiet | gzip -1) > image.cpio.gz
rm -rf ./image
echo "image.cpio.gz is ready"
