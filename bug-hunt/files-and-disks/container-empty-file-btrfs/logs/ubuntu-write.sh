# a container folder on btrfs, one power cut (instant reset by sysrq, nothing written back)
for m in xor raid6_pq libcrc32c blake2b_generic btrfs overlay; do [ "$(uname -r)" = 6.8.0-163-generic ] && [ -e /mod/$m.ko ] && insmod /mod/$m.ko; done; ln -sf busybox /bin/mv
D=/tmp/d; M=/tmp/m; mkdir -p $D $M; mount -t btrfs /dev/vda $D || echo "mount failed"; mkdir -p $D/l $D/u $D/w
for i in 1 2 3 4 5 6 7 8 9 10; do mkdir $D/l/app$i; seq 1 400 > $D/l/app$i/app.conf; seq 1 400 > $D/l/app$i/left-alone.conf; done
mount -t overlay ov -o lowerdir=$D/l,upperdir=$D/u,workdir=$D/w $M; for i in 1 2 3 4 5 6 7 8 9 10; do echo x > $M/app$i/earlier; done; sync; sleep 1
for i in 1 2 3 4 5 6 7 8 9 10; do chmod 600 $M/app$i/app.conf; echo "127.0.0.1 new" > $M/app$i/hosts.tmp; fsync $M/app$i/hosts.tmp; mv $M/app$i/hosts.tmp $M/app$i/hosts; fsync $M/app$i; done
echo "before the cut: $(wc -c < $M/app1/app.conf) bytes"; echo "POWER CUT"; sleep 0.2; echo b > /proc/sysrq-trigger; sleep 5
