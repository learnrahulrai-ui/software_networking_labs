export CONF=1 ORD='2 3 0 1'; . $(dirname $(sed 's/.*script=\([^ ]*\).*/\1/' /proc/cmdline))/swap-and-grow.sh
