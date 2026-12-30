#!/bin/bash
# run.sh SCRIPT [memory] [seconds] : run a script in a private test machine (User Mode Linux). Needs ./linux and ./vfy.
R=$(dirname $(realpath $0)); S=$(realpath $1); T=${3:-55}
TMPDIR=${TD:-/dev/shm} timeout -k 3 $T $R/linux mem=${2:-3G} ncpus=4 seccomp=on root=/dev/root rootfstype=hostfs rootflags=/ ro init=$R/init.sh script=$S lab=$R scsi_debug.add_host=0 con=null con0=fd:0,fd:1 quiet loglevel=${LL:-4} </dev/null 2>&1 | tr -d '\r'
