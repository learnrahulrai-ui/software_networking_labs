export FIX=1 ORDER=after
. $(dirname $(sed "s/.*script=\([^ ]*\).*/\1/" /proc/cmdline))/repro.sh
