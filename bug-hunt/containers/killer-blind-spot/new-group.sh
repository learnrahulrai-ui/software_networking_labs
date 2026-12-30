#!/bin/sh
# a process whose main thread has exited is moved to another group, then that group runs out of memory
cd /sys/fs/cgroup; echo "+memory" > cgroup.subtree_control
for mode in main thread; do
  mkdir old new; echo 60M > new/memory.max; echo 0 > new/memory.swap.max 2>/dev/null
  if [ $mode = thread ]; then hog 100 wait thread & else hog 100 wait & fi
  P=$!; echo $P > old/cgroup.procs; sleep 1
  echo $P > new/cgroup.procs
  echo "--- main thread: $mode   old procs: $(cat old/cgroup.procs)  new procs: $(cat new/cgroup.procs) new threads: $(cat new/cgroup.threads | tr '\n' ' ')"
  kill -USR1 $P; sleep 6
  echo "new events: $(grep -E 'oom' new/memory.events | tr '\n' ' ') current $(cat new/memory.current)"
  if [ -d /proc/$P/task ] && [ -n "$(cat new/cgroup.threads)" ]; then
     A=$(cat /proc/$P/task/*/stat | awk '{s+=$14+$15} END{print s}'); sleep 2; B=$(cat /proc/$P/task/*/stat | awk '{s+=$14+$15} END{print s}')
     echo "STILL ALIVE after 8 s, cpu ticks in last 2 s: $((B-A))"
  else echo "process is gone (killed)"; fi
  dmesg | grep -E "no killable|Killed process" | tail -2
  kill -9 $P 2>/dev/null; sleep 1; rmdir old new; dmesg -c > /dev/null
done
