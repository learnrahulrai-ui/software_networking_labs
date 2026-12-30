#!/bin/bash
# usage: cut-pack.sh <folder of a built Git>   How many objects does "git unpack-objects -r" save from a pack whose last tenth is missing?
G=$1; T=$(mktemp -d); cd $T
export GIT_EXEC_PATH=$G HOME=$T; git() { $G/git "$@"; }
git init -q src; cd src; git config user.name a; git config user.email a@b
for i in $(seq 1 60); do head -c 3000 /dev/urandom | base64 > f$i; done; git add .; git commit -qm one
git repack -adq; p=$(ls .git/objects/pack/*.pack); s=$(stat -c %s $p)
head -c $((s*9/10)) $p > ../cut.pack   # last tenth of the file is missing
cd ..; git init -q dst; cd dst
git unpack-objects -r < ../cut.pack; echo "exit $?"
echo "objects saved: $(find .git/objects -type f | wc -l) of 62"
rm -rf $T
