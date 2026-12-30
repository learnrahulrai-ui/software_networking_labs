#!/bin/bash
# Run as root in a throw-away virtual machine with systemd and cgroup v2.
# Usage: ./reproduce.sh /path/to/crun
set -u
CRUN=${1:-crun}; W=$(mktemp -d)
opts(){ grep ' /sys/fs/cgroup ' /proc/mounts | cut -d' ' -f4; }
mk(){ # $1 = dir, $2 = host or private
  mkdir -p "$1/rootfs/bin"; cp /usr/bin/busybox "$1/rootfs/bin/"; ln -sf busybox "$1/rootfs/bin/sleep"
  (cd "$1" && rm -f config.json && "$CRUN" spec)
  python3 - "$1/config.json" "$2" <<'P'
import json,sys
p=sys.argv[1]; c=json.load(open(p)); ns=c['linux']['namespaces']
c['process']['terminal']=False; c['process']['args']=['/bin/sleep','1']
c['linux']['namespaces']=[n for n in ns if n['type']!='cgroup']+([] if sys.argv[2]=='host' else [{'type':'cgroup'}])
json.dump(c,open(p,'w'))
P
}
echo "before:                $(opts)"
mk "$W/p" private; "$CRUN" --systemd-cgroup run -b "$W/p" own-$$;  echo "after own view:        $(opts)"
mk "$W/h" host;    "$CRUN" --systemd-cgroup run -b "$W/h" host-$$; echo "after the host's view: $(opts)"
mount -o remount,nsdelegate,memory_recursiveprot /sys/fs/cgroup;   echo "put back by hand:      $(opts)"
rm -rf "$W"
