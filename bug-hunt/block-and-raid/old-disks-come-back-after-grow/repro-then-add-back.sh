export CONF=1 INITRD=1 ADDBACK=1; . $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/swap-and-grow.sh
