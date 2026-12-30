#!/bin/sh
# slice s has the limit. The process's first group is gone. Who is killed when s is full?
cd /sys/fs/cgroup; echo "+memory" > cgroup.subtree_control
for mode in main thread; do
  mkdir s; echo "+memory" > s/cgroup.subtree_control; echo 150M > s/memory.max; echo 0 > s/memory.swap.max
  mkdir s/old s/new s/db
  hog 40 & D=$!; echo $D > s/db/cgroup.procs; 
  if [ $mode = thread ]; then hog 200 wait thread & else hog 200 wait & fi
  P=$!; echo $P > s/old/cgroup.procs; sleep 1; echo $P > s/new/cgroup.procs; rmdir s/old && echo "old group removed"
  kill -USR1 $P; sleep 6
  [ -n "$(cat s/db/cgroup.threads)" ] && a=alive || a=KILLED; [ -n "$(cat s/new/cgroup.threads)" ] && b=alive || b=killed
  echo "--- main thread: $mode   small bystander: $a   big process: $b"
  dmesg | grep -E "Killed process" | tail -2
  kill -9 $P $D 2>/dev/null; sleep 1; rmdir s/new s/db s; dmesg -c > /dev/null
done
