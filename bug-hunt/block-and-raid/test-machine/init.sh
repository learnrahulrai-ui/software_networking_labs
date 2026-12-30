#!/bin/bash
export PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/tmp
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t tmpfs t /tmp; mount -t tmpfs t /run; mount -t tmpfs t /mnt
mount -t devtmpfs dev /dev 2>/dev/null; mkdir -p /dev/shm /dev/pts; mount -t tmpfs t /dev/shm; mount -t configfs c /sys/kernel/config 2>/dev/null; mount -t debugfs d /sys/kernel/debug 2>/dev/null
mkdir -p /run/lock /run/lvm /run/mdadm /tmp/w; mount -t tmpfs t /etc/lvm/backup 2>/dev/null; mount -t tmpfs t /etc/lvm/archive 2>/dev/null
echo 1 > /proc/sys/kernel/printk_devkmsg 2>/dev/null; S=$(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline)
export LAB=$(sed "s/.*lab=\([^ ]*\).*/\1/" /proc/cmdline); cd /tmp/w; bash $S; echo "SCRIPT EXIT $?"; sync; echo o > /proc/sysrq-trigger; sleep 5; reboot -f
