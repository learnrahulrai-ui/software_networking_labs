export FIX=1 CMD='lvcreate -y -q -s -L 60M -n s vg/x;lvremove -y -q vg/s'
. $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/files.sh
