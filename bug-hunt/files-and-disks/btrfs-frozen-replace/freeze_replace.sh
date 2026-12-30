#!/bin/bash
# btrfs: start a disk replacement while the file system is frozen for a backup.
# Needs root.  Makes, uses and deletes only its own image files in the current folder.
#   ./freeze_replace.sh        freeze for 1 s, start the replacement in that second
#   ./freeze_replace.sh apart  control: the replacement starts after the freeze
set -u
D=$(mktemp -d ./fr.XXXXXX) || exit 1
mkdir "$D/mnt"; truncate -s 600M "$D/a" "$D/b"
A=$(losetup -f --show "$D/a"); B=$(losetup -f --show "$D/b")
mkfs.btrfs -q -f "$A"; mount "$A" "$D/mnt"
head -c 50M /dev/urandom > "$D/mnt/file"; btrfs filesystem sync "$D/mnt"
echo "kernel $(uname -r)"; echo "freeze_replace test $$" > /dev/kmsg
fsfreeze -f "$D/mnt"
[ "${1:-}" = apart ] && fsfreeze -u "$D/mnt"
btrfs replace start -B -f "$A" "$B" "$D/mnt" > "$D/out" 2>&1 &
sleep 1
[ "${1:-}" = apart ] || fsfreeze -u "$D/mnt"
wait
grep -v TRIM "$D/out"
btrfs replace status -1 "$D/mnt"
echo "mounted now as: $(findmnt -no OPTIONS "$D/mnt" | cut -d, -f1)"
if echo hello > "$D/mnt/new" 2>/dev/null; then echo "a new file can be written"; else echo "a new file can NOT be written"; fi
dmesg | sed -n "/freeze_replace test $$/,\$p" | grep -E "BTRFS.*(error|readonly)"
umount "$D/mnt"; losetup -d "$A" "$B"; rm -f "$D/a" "$D/b" "$D/out"; rmdir "$D/mnt" "$D"
