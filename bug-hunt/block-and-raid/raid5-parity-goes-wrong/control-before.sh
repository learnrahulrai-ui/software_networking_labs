export ORDER=before
. $(dirname $(sed "s/.*script=\([^ ]*\).*/\1/" /proc/cmdline))/repro.sh
