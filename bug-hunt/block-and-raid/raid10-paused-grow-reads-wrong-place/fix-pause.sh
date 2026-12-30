export HOW=pause CUTS=1 WR=1 FIX=1
. $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/blocks.sh
