#!/bin/bash
# run.sh TEST.sh BZIMAGE [memory MB] [CPUs] [seconds] [more qemu options]
# Example: ./run.sh never-frozen.sh ~/linux/arch/x86/boot/bzImage
# Kernel: x86_64_defconfig plus MEMCG, CPUSETS, CGROUP_FREEZER, CGROUP_PIDS, EXT4_FS, VIRTIO_BLK, all built in.
T=$1; K=$2; M=${3:-1024}; C=${4:-2}; O=${5:-90}; shift $(( $# < 5 ? $# : 5 ))
timeout $O qemu-system-x86_64 -accel tcg,thread=multi -cpu max -m $M -smp $C -nographic -no-reboot -kernel "$K" \
  -initrd "$(dirname "$0")/root.cpio.gz" -append "console=ttyS0 quiet loglevel=4 panic=1 t=$T nokaslr" "$@" 2>&1 | sed 's/\r$//'
