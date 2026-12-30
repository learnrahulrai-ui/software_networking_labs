#!/bin/bash
# Does container output arrive whole? Compares two conmon builds.
# Usage, as root on a test machine: ./reproduce.sh OLD_CONMON NEW_CONMON
#   old = conmon at 4ceae7092e55^    new = conmon at 91719a2 (main, 2026-12-16)
# Needs: podman, runc, a static busybox at /usr/bin/busybox.
set -u
OLD=$1; NEW=$2; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$W/r/bin"; cp /usr/bin/busybox "$W/r/bin/"; for a in sh seq sleep; do ln -s busybox "$W/r/bin/$a"; done
tar -C "$W/r" -c . | podman import -q - lostout:1 >/dev/null
P(){ podman --cgroup-manager=cgroupfs --runtime "$(command -v runc)" --conmon "$@"; }
want=$(seq 1 2000000 | wc -c); echo "the container writes $want bytes"
for c in "$OLD" "$NEW"; do
  echo "== $c"
  P "$c" run --rm --network=none lostout:1 /bin/seq 1 2000000 >"$W/f"; e=$?
  echo "run  > file        : $(wc -c <"$W/f") bytes, exit code $e"
  P "$c" run --rm --network=none lostout:1 /bin/seq 1 2000000 | gzip -9 | gunzip >"$W/g"; e=${PIPESTATUS[0]}
  echo "run  | gzip -9     : $(wc -c <"$W/g") bytes, exit code $e"
  n=lostout-$$-$RANDOM; P "$c" run -d --name $n --network=none lostout:1 /bin/sleep 100 >/dev/null
  P "$c" exec $n /bin/seq 1 2000000 | gzip -9 | gunzip >"$W/h"; e=${PIPESTATUS[0]}
  echo "exec | gzip -9     : $(wc -c <"$W/h") bytes, exit code $e"
  P "$c" rm -f -t 0 $n >/dev/null
done
podman rmi lostout:1 >/dev/null
