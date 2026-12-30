#!/bin/bash
# usage: KERNEL=/path/bzImage ./run.sh test_restart.sh [internal|lockless]
# Starts a small virtual machine with three new 128 MiB disks (files made here, removed at the end).
cd "$(dirname "$0")" || exit 1
T=$1; BM=${2:-internal}
for d in a b c; do rm -f disk-$d.img; truncate -s 128M disk-$d.img; done
timeout 200 qemu-system-x86_64 -machine q35 -accel ${ACCEL:-tcg} -cpu max -smp 2 -m 1G \
  -kernel "${KERNEL:?set KERNEL to a kernel image}" -initrd image.cpio.gz \
  -append "console=ttyS0 panic=5 t=$T bm=$BM" -nographic -no-reboot \
  -drive file=disk-a.img,if=virtio,format=raw -drive file=disk-b.img,if=virtio,format=raw \
  -drive file=disk-c.img,if=virtio,format=raw | grep -a -A300 "^=== kernel"
rm -f disk-a.img disk-b.img disk-c.img
