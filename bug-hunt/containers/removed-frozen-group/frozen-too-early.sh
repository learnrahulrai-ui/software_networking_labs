#!/bin/sh
# after one such removal, the parent says "frozen" while a task in another child is still running kernel work
# d holds a task stuck in a write to a frozen file system, so it cannot freeze. Correct answer for p: frozen 0.
mount -t ext4 /dev/vda /mnt
cd /sys/fs/cgroup
for mode in wait nowait; do
  mkdir p p/c p/d
  hog 300 >/dev/null & P=$!; echo $P > p/c/cgroup.procs; sleep 5
  echo 1 > p/c/cgroup.freeze; sleep 1; echo 1 > p/c/cgroup.kill
  if [ $mode = wait ]; then while grep -q "populated 1" p/c/cgroup.events; do :; done; rmdir p/c
  else until rmdir p/c 2>/dev/null; do :; done; fi
  sleep 3
  fsfreeze --freeze /mnt
  sh -c 'echo $$ > /sys/fs/cgroup/p/d/cgroup.procs; echo hello > /mnt/f.'$mode & Q=$!; sleep 1
  echo 1 > p/cgroup.freeze; sleep 2
  echo "--- $mode: p $(grep frozen p/cgroup.events)   d $(grep frozen p/d/cgroup.events)   writer state $(cut -d' ' -f3 /proc/$Q/stat)"
  fsfreeze --unfreeze /mnt; sleep 1
  echo "   writer let go:  p $(grep frozen p/cgroup.events)   d $(grep frozen p/d/cgroup.events)"
  echo 0 > p/cgroup.freeze; sleep 1; wait $Q; rmdir p/d p
done
