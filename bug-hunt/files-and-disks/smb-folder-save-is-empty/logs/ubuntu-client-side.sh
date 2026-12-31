for m in netfs libarc4 libdes cmac ccm md4 nls_ucs2_utils cifs_arc4 cifs_md4 cifs; do [ -e /mod/$m.ko ] && insmod /mod/$m.ko; done 2>&1 | grep -v exists
for a in ifconfig route mv; do ln -sf busybox /bin/$a; done; ifconfig lo 127.0.0.1 up; I=$(ls /sys/class/net | grep -v lo | head -1); ifconfig $I 10.0.2.15 netmask 255.255.255.0 up; route add default gw 10.0.2.2; M=/tmp/m; mkdir -p $M; sleep 2; cifsmnt $M
for i in 1 2 3 4 5; do
  echo OLD > $M/f$i; echo OLD > $M/g$i; fsync $M/f$i; fsync $M/g$i; fsync $M; echo "READY $i"; sleep 8
  echo NEW > $M/t$i; fsync $M/t$i && mv $M/t$i $M/f$i && fsync $M && rm $M/g$i && fsync $M && echo "SAVED $i, client reads $(cat $M/f$i)"; sleep 3
done; echo ALLDONE
