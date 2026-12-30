#!/bin/sh
# remove a frozen group while its last process is still exiting, then freeze the parent
cd /sys/fs/cgroup
for mode in wait nowait; do
  mkdir p p/c p/d
  hog 300 & P=$!; echo $P > p/c/cgroup.procs; sleep 5
  echo 1 > p/c/cgroup.freeze; sleep 1; echo "--- $mode: c $(grep frozen p/c/cgroup.events)"
  echo 1 > p/c/cgroup.kill
  if [ $mode = wait ]; then while grep -q "populated 1" p/c/cgroup.events; do :; done; rmdir p/c
  else until rmdir p/c 2>/dev/null; do :; done; echo "removed; process state: $(cut -d' ' -f3 /proc/$P/stat 2>/dev/null)"; fi
  sleep 3
  sh -c 'while :; do :; done' & Q=$!; 
  echo 1 > p/cgroup.freeze; sleep 2
  echo "p with an empty child d:  p $(grep frozen p/cgroup.events)  d $(grep frozen p/d/cgroup.events)"
  echo 0 > p/cgroup.freeze; rmdir p/d; sleep 1
  echo 1 > p/cgroup.freeze; sleep 2; echo "p with no children:       p $(grep frozen p/cgroup.events)"; echo 0 > p/cgroup.freeze
  kill -9 $Q; sleep 1; rmdir p
done
