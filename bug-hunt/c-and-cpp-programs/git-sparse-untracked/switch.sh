#!/bin/bash
# usage: switch.sh <folder of a built git, or "-" for the installed one>
# main got a new file notes.txt. You are on topic and have your own notes.txt, not added yet.
G=$1; export HOME=/nonexistent GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@example.com GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@example.com
[ "$G" = - ] || export PATH=$G:$PATH GIT_EXEC_PATH=$G GIT_TEMPLATE_DIR=$G/templates/blt
git version
for sparse in no yes; do
 for cmd in "switch main" "checkout main" "merge main" "pull . main" "cherry-pick main"; do
  T=$(mktemp -d); cd "$T"; git init -q; git symbolic-ref HEAD refs/heads/main; mkdir src docs
  echo 1 > src/a.c; echo 1 > docs/b; echo 1 > README; git add .; git commit -qm base; git branch topic
  echo "from main" > src/notes.txt; git add .; git commit -qm "add notes"; git checkout -q topic
  [ $sparse = yes ] && { git sparse-checkout init --cone; git sparse-checkout set src; }
  echo "my own notes, 3 hours of work" > src/notes.txt
  out=$(git $cmd 2>&1); rc=$?
  echo "sparse checkout: $sparse | git $cmd | exit code $rc | src/notes.txt: $(cat src/notes.txt) | $(git fsck --lost-found 2>/dev/null | wc -l) copies in Git"
  [ "$sparse $cmd" = "yes switch main" ] && echo "$out" | sed 's/^/      Git says: /'
  cd /; rm -rf "$T"
 done; done
