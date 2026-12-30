export S=1 PASSES=40 FIX=1; . $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/database.sh
