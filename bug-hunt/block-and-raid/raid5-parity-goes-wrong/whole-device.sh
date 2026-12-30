export FS=raw ORDER=before LOSE=0
. $(dirname $(sed "s/.*script=\([^ ]*\).*/\1/" /proc/cmdline))/repro.sh
