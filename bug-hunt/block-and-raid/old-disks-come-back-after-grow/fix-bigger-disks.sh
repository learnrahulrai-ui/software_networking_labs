export CONF=1 INITRD=1 SIZEFIX=1 MD=$LAB/mdadm-fix; . $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/swap-and-grow.sh
