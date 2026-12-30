export MK='--type raid10 -i2 -m1' CONV='lvconvert -y -q --stripes 3 vg/x' CMD='lvchange -y -q --maxrecoveryrate 9000 vg/x'
. $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/files.sh
