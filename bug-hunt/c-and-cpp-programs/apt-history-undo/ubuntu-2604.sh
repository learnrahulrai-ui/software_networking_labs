#!/bin/bash
# usage: ubuntu-2604.sh <new empty folder>     needs root, debootstrap and about 700 MB. Makes a small, real Ubuntu 26.04 LTS in the folder.
F=$1; [ -d "$F" ] && [ -z "$(ls -A "$F")" ] || { echo "give me a new empty folder"; exit 1; }
S=/usr/share/debootstrap/scripts; sc=$([ -e $S/resolute ] || echo $S/gutsy)
debootstrap --variant=minbase --components=main,universe resolute "$F" http://archive.ubuntu.com/ubuntu $sc | tail -1
echo "deb http://archive.ubuntu.com/ubuntu resolute main universe
deb http://archive.ubuntu.com/ubuntu resolute-updates main universe" > "$F/etc/apt/sources.list"; rm -f "$F"/etc/apt/sources.list.d/*
mount -t proc proc "$F/proc"; mount -t devpts devpts "$F/dev/pts"
cat > "$F/root/go.sh" <<'IN'
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
last() { apt history-list 2>/dev/null | awk '$1 ~ /^[0-9]+$/ {if ($1 > m) m = $1} END {print m + 0}'; }
have() { for p in "$@"; do echo "      $p $(dpkg-query -W -f '${Version} ${db:Status-Status}' $p)"; done; }
run() { echo "\$ apt $*"; apt "$@" -y > /tmp/o 2>&1; r=$?; grep -A4 "^REMOVING\|^DOWNGRADING\|^Error" /tmp/o | grep "^[A-Z ]*:\|^  [a-z]" | cut -c1-100; echo "   exit $r"; sleep 1.1; }
apt-get update > /dev/null 2>&1; apt-get install -y apt > /dev/null 2>&1; apt --version
echo "--- 1. undo a reinstall"; run install curl git; run reinstall ca-certificates; run history-undo $(last); have ca-certificates
echo "--- 2. undo an upgrade, then redo it"; have tar; run install --only-upgrade tar; have tar; n=$(last); run history-undo $n --allow-downgrades; have tar; run history-redo $n --allow-downgrades; have tar
echo "--- 3. go back to an earlier time"; run install tree; n=$(last); have perl git gpgv; run reinstall perl; run install --only-upgrade gpgv; have gpgv; run history-rollback $n --allow-downgrades; have perl git gpgv
IN
chroot "$F" bash /root/go.sh; umount "$F/dev/pts" "$F/proc"
