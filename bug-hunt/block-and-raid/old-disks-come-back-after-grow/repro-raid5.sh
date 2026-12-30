export CONF=1 INITRD=1 LV=5; . $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/one-old-disk.sh
