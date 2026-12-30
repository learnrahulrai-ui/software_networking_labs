#!/bin/sh
# how often: 20 fresh parents for each size of process. The child is removed by a small C program that retries rmdir.
cd /sys/fs/cgroup
for mb in 0 10 50 200; do
 bad=0; i=0
 while [ $i -lt 20 ]; do i=$((i+1))
  mkdir p p/c; hog $mb > /tmp/o & P=$!; echo $P > p/c/cgroup.procs; until grep -q touched /tmp/o; do usleep 10000; done; echo > /tmp/o
  echo 1 > p/c/cgroup.freeze; until grep -q "frozen 1" p/c/cgroup.events; do :; done
  rmloop p/c
  wait $P 2>/dev/null; usleep 100000; echo 1 > p/cgroup.freeze; usleep 50000; grep -q "frozen 1" p/cgroup.events || bad=$((bad+1)); rmdir p
 done; echo "--- process of $mb MB: parent stuck at frozen 0 in $bad of 20"
done 2>/dev/null
