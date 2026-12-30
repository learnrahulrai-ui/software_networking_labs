#!/bin/bash
# $1 = trim or plain.  The copy is held to 100 MB/s so both jobs overlap.
# Needs root.  Makes, uses and deletes only its own image files under /tmp/bt.
set -u
W=/tmp/bt/$1; mkdir -p $W/mnt; cd $W || exit 1; rm -f a b stop; truncate -s 2G a; truncate -s 2G b
A=$(losetup -f --show a); B=$(losetup -f --show b)
mkfs.btrfs -q -f -d single -m single $A; mount $A mnt
for i in 1 2 3 4 5 6 7; do head -c 100M /dev/urandom > mnt/f$i; done; sync; (cd mnt; sha256sum f*) > sums
U=$(findmnt -no UUID mnt); echo 100M > /sys/fs/btrfs/$U/devinfo/1/scrub_speed_max
echo "fstrim runs during copy: $1"
if [ $1 = trim ]; then ( n=0; while [ ! -f stop ]; do fstrim mnt && n=$((n+1)); sleep 0.5; done; echo "fstrim ran $n times" ) & fi
timeout 40 btrfs replace start -B -f $A $B mnt; echo "replace exit code $?"; touch stop; wait
btrfs replace status -1 mnt; sync; echo 3 > /proc/sys/vm/drop_caches
(cd mnt; sha256sum -c ../sums 2>&1) | tail -9; echo "bad files: $(cd mnt; sha256sum -c ../sums 2>/dev/null | grep -c FAILED) of 7"
umount mnt; losetup -d $A $B; rm -f a b; echo finished
