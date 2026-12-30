#!/bin/bash
# usage: switch-commands.sh <folder of a built git, or - for the installed one>
# app has the submodule lib. main: lib at v2, with a new file notes.txt and a changed code.c. topic: lib at v1.
# You are on topic, submodule.recurse=true. Case 1: your own new lib/notes.txt. Case 2: your change in lib/code.c.
G=$1; export HOME=/nonexistent GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@example.com GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@example.com
[ "$G" = - ] || export PATH=$G:$PATH GIT_EXEC_PATH=$G GIT_TEMPLATE_DIR=$G/templates/blt
git version; P="git -c protocol.file.allow=always"
for what in notes.txt code.c; do
 for cmd in "switch main" "checkout main" "checkout -m main" "checkout -B new main" "reset --keep main" "merge main" "rebase main" "pull . main" "pull --rebase . main"; do
  T=$(mktemp -d); cd "$T"; git init -q lib; (cd lib; echo 1 > code.c; git add .; git commit -qm v1; echo "from the library" > notes.txt; echo 2 >> code.c; git add .; git commit -qm v2)
  git init -q app; cd app; git symbolic-ref HEAD refs/heads/main; echo app > app.c; git add .; git commit -qm app; $P submodule --quiet add "$T/lib" lib; git -C lib checkout -q HEAD~1; git add lib; git commit -qm "lib v1"; git branch topic; git -C lib checkout -q -; git commit -qam "lib v2"
  git checkout -q topic; $P submodule --quiet update; git config submodule.recurse true; [ $what = code.c ] && git checkout -q topic
  echo "my own work" >> lib/$what
  git $cmd >out 2>&1; rc=$?
  grep -q "my own work" lib/$what && r=kept || r="LOST, no word about it: $(grep -c "lib" out) lines"
  echo "my work in lib/$what | git $cmd | exit code $rc | $r"
  cd /; rm -rf "$T"
 done; done
