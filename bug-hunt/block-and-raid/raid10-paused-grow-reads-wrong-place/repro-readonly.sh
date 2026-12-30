export HOW=ro CUTS=1
. $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/blocks.sh
