#!/bin/bash
# build the initramfs from src/init, busybox and the test programs
cd .; rm -f root.cpio.gz; R=$(mktemp -d ./rXXXX); mkdir -p $R/{bin,proc,sys,dev,t,tmp,etc,mnt,sys}
cp /bin/busybox $R/bin/; cp src/init $R/init; cp hog $R/t/; for f in tests/*; do cp $f $R/t/; done; chmod +x $R/init $R/t/*
(cd $R && find . | cpio -o -H newc 2>/dev/null | gzip -1) > root.cpio.gz; rm -rf ./r????
