#!/bin/bash
# usage: stash.sh <folder of a built git, or - for the installed one>
# app has the submodule lib. You changed app.c and lib/code.c, nothing is committed. submodule.recurse is off or on.
G=$1; export HOME=/nonexistent GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@example.com GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@example.com
[ "$G" = - ] || export PATH=$G:$PATH GIT_EXEC_PATH=$G GIT_TEMPLATE_DIR=$G/templates/blt
git version; P="git -c protocol.file.allow=always"
for rec in false true; do
 for cmd in "stash push" "stash push -u" "stash push -k" "stash push -- app.c" "rebase --autostash main" "pull --rebase --autostash . main" "merge --autostash main" "checkout -m main"; do
  T=$(mktemp -d); cd "$T"; git init -q lib; (cd lib; echo 1 > code.c; git add .; git commit -qm v1)
  git init -q app; cd app; git symbolic-ref HEAD refs/heads/main; echo app > app.c; git add .; git commit -qm app; $P submodule --quiet add "$T/lib" lib; git commit -qm "lib v1"; git branch topic
  echo other > other.c; git add .; git commit -qm more; git checkout -q topic; git config submodule.recurse $rec
  echo "my own work" >> lib/code.c; echo "my own work" >> app.c
  git $cmd >out 2>&1; rc=$?
  a=$(grep -q "my own work" app.c && echo "in the file" || { git stash show -p 2>/dev/null | grep -q "+my own work" && echo "in the stash" || echo LOST; })
  b=$(grep -q "my own work" lib/code.c && echo "in the file" || { git -C lib stash list 2>/dev/null | grep -q . && echo "in the stash" || echo "LOST"; })
  echo "submodule.recurse=$rec | git $cmd | exit code $rc | app.c: $a | lib/code.c: $b"
  [ "$rec $cmd" = "true stash push" ] && sed 's/^/      Git says: /' out
  cd /; rm -rf "$T"
 done; done
