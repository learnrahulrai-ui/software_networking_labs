#!/bin/bash
# run.sh TEST [bzImage] [mem] [cpus] [timeout] [extra qemu args]
T=$1; K=${2:-bzImage}; M=${3:-1536}; C=${4:-2}; O=${5:-55}; shift 5 2>/dev/null
timeout $O qemu-system-x86_64 -accel tcg,thread=multi -cpu max -m $M -smp $C -nographic -no-reboot -kernel $K -initrd ./root.cpio.gz -append "console=ttyS0 quiet loglevel=4 panic=1 t=$T nokaslr mitigations=off" "$@" 2>&1 | sed 's/\r$//'
