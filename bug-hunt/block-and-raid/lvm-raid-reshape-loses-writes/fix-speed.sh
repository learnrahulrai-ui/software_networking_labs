export FIX=1 CMD='lvchange -y -q --maxrecoveryrate 9000 vg/x'
. $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/files.sh
