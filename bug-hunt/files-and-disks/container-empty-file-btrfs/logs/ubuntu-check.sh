for m in xor raid6_pq libcrc32c blake2b_generic btrfs overlay; do [ "$(uname -r)" = 6.8.0-163-generic ] && [ -e /mod/$m.ko ] && insmod /mod/$m.ko; done
D=/tmp/d; M=/tmp/m; mkdir -p $D $M; mount -t btrfs /dev/vda $D || echo "mount failed"; mount -t overlay ov -o lowerdir=$D/l,upperdir=$D/u,workdir=$D/w $M
e=0; k=0; h=0; for i in 1 2 3 4 5 6 7 8 9 10; do [ $(wc -c < $M/app$i/app.conf) = 0 ] && e=$((e+1)); cmp -s $M/app$i/left-alone.conf $D/l/app$i/left-alone.conf && k=$((k+1)); [ -s $M/app$i/hosts ] && h=$((h+1)); done
echo "RESULT $(uname -r): app.conf is empty in $e of 10 folders. hosts (saved) is fine in $h of 10. left-alone.conf is fine in $k of 10"; ls -la $M/app1
