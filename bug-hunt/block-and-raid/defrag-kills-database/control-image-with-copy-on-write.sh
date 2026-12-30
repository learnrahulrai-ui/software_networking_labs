export S=1 PASSES=30 COW=1; . $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/image.sh
