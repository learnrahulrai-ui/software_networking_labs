# container layers on ext4, the way Docker's overlay2 lays them out
for how in fdatasync odsync fsync; do
  T=/tmp/os; mkdir -p $T/d $T/m; dd if=/dev/zero of=$T/img bs=1M count=64 2>/dev/null; mkfs.ext4 -q -F $T/img
  mount -t ext4 -o loop $T/img $T/d; mkdir -p $T/d/image $T/d/diff $T/d/work
  echo "OLD TEXT from the image" > $T/d/image/app.conf; sync; sleep 1
  L="lowerdir=$T/d/image,upperdir=$T/d/diff,workdir=$T/d/work"
  mount -t overlay overlay -o $L $T/m; ovl_save $T/m/app.conf $how $T/d; umount $T/m; umount $T/d
  mount -t ext4 -o loop $T/img $T/d; mount -t overlay overlay -o $L $T/m; echo "$(uname -r) $how: $(ovl_save $T/m/app.conf CHECK)"; umount $T/m; umount $T/d
done
