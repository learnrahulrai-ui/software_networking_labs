export MK='--type raid6 -i3' CONV='lvconvert -y -q --stripes 4 vg/x' CMD='lvchange -y -q --maxrecoveryrate 9000 vg/x'
. $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/files.sh
