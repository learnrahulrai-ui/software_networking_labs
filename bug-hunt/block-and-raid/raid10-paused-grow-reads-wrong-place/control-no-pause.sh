export HOW=none WR=1
. $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/files.sh
