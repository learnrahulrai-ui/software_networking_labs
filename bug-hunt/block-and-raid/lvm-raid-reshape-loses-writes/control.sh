export CMD='sleep 0.5'
. $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/files.sh
