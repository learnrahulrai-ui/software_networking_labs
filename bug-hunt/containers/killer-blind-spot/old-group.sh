#!/bin/sh
# the group the process left runs out of memory. Who is killed?
cd /sys/fs/cgroup; echo "+memory" > cgroup.subtree_control
for mode in main thread; do
  mkdir old new; echo 60M > old/memory.max; echo 0 > old/memory.swap.max
  if [ $mode = thread ]; then hog 200 wait thread & else hog 200 wait & fi
  P=$!; echo $P > old/cgroup.procs; sleep 1; echo $P > new/cgroup.procs
  kill -USR1 $P; sleep 3
  sh -c 'echo $$ > old/cgroup.procs; exec hog 100' & Q=$!
  sleep 6
  echo "--- main thread: $mode  moved process $P (200 MB in new) , real cause $Q (in old)"
  [ -n "$(cat new/cgroup.threads)" ] && echo "moved process: alive" || echo "moved process: KILLED"
  [ -n "$(cat old/cgroup.threads)" ] && echo "real cause: alive" || echo "real cause: killed"
  dmesg | grep -E "Killed process" | tail -3
  kill -9 $P $Q 2>/dev/null; sleep 1; rmdir old new; dmesg -c > /dev/null
done
