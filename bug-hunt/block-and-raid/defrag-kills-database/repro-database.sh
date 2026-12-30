export S=1 PASSES=40; . $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/database.sh
