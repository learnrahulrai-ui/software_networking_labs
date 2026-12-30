export BB=1 AA=1 FIX=1; . $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/halves.sh
