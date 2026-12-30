#!/bin/bash
# usage: one_bad_byte.sh <dir-with-old-git> <dir-with-new-git>
# One pack of 62 objects, one byte flipped at 20 places. How many objects does "git unpack-objects -r" save?
T=$(mktemp -d); export HOME=$T; cd "$T" || exit 1
run() { d=$1; shift; GIT_EXEC_PATH=$d GIT_TEMPLATE_DIR=$T/none "$d/git" "$@"; }
mkdir none; run "$2" init -q src; cd src
run "$2" config user.name a; run "$2" config user.email a@example.com
for i in $(seq 1 60); do head -c 3000 /dev/urandom | base64 > f$i; done
run "$2" add . ; run "$2" commit -qm one; run "$2" repack -adq
cp .git/objects/pack/*.pack ../good.pack; cd ..; chmod u+w good.pack; s=$(stat -c %s good.pack)
echo "pack bytes: $s, objects: 62"; echo "bad byte at | old saves | new saves"
for k in $(seq 1 20); do
  at=$((s*k/21)); cp good.pack bad.pack
  b=$(od -An -tu1 -j$at -N1 good.pack); printf "$(printf '\\x%02x' $((b^255)))" | dd of=bad.pack bs=1 seek=$at conv=notrunc 2>/dev/null
  r=""; for g in "$1" "$2"; do rm -rf dst; run "$g" init -q dst; (cd dst; run "$g" unpack-objects -r -q < ../bad.pack >/dev/null 2>&1); r="$r | $(find dst/.git/objects -type f -path '*/??/*' | wc -l)"; done
  echo "$at$r"
done
rm -rf "$T"
