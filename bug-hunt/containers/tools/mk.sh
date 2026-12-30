#!/bin/bash
# Build root.cpio.gz: busybox (static), the small C programs here and every test script of the pages next door.
set -e; cd "$(dirname "$0")"; R=$(mktemp -d)
mkdir -p $R/{bin,proc,sys,dev,t,tmp,mnt}
cp "$(command -v busybox)" $R/bin/busybox; cp init $R/init
for c in *.c; do gcc -O1 -static -pthread -o $R/t/${c%.c} $c; done
cp ../*/*.sh $R/t/; chmod +x $R/init $R/t/*
(cd $R && find . | cpio -o -H newc 2>/dev/null | gzip -1) > root.cpio.gz; echo "made root.cpio.gz from $R"
