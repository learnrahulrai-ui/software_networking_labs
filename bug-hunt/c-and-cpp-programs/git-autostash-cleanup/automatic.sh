#!/bin/bash
# usage: auto_maint.sh <git-dir>  Only what Git starts by itself: "git maintenance run --auto", as after commit, fetch, merge.
G=$1; T=$(mktemp -d); export HOME=$T GIT_EXEC_PATH=$G GIT_TEMPLATE_DIR=$T/none GIT_EDITOR=true; mkdir $T/none; cd $T
git() { $G/git "$@"; }
git init -q -b main r; cd r; git config user.name a; git config user.email a@example.com; git config maintenance.autoDetach false; git config gc.autoDetach false
echo base > f; echo notes > notes; git add .; git commit -qm base; git switch -qc topic; echo topic > f; git commit -qam topic
git switch -q main; echo main > f; git commit -qam main; git switch -q topic; echo "my work of today" >> notes
git rebase --autostash main >/dev/null 2>&1; s=$(cat .git/rebase-merge/autostash)
for d in 1 2 3; do
  # a day of work in another branch of the same repository, in a second worktree
  [ -d ../w ] || git worktree add -q ../w main -b other 2>/dev/null
  (cd ../w; for i in $(seq 1 7000); do echo "$d $i" ; done | split -l 1 -a 5 - x$d; git add . ; git commit -qm "day $d")
  [ $d = 1 ] || sleep 2
  GIT_TRACE=$T/tr git -c gc.pruneExpire=$([ $d = 1 ] && echo 2.weeks.ago || echo 1.second.ago) maintenance run --auto >/dev/null 2>&1
  echo "round $d: $(grep -o 'repack .*' $T/tr | head -1 | cut -c1-90) | stash $(git cat-file -e $s 2>/dev/null && echo there || echo DELETED)"; rm -f $T/tr
done; rm -rf $T
