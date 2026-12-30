#!/bin/bash
# usage: two_gc.sh <git-dir>   Two clean-ups, one early and one late, while a rebase or a merge waits for the user.
G=$1; T=$(mktemp -d); export HOME=$T GIT_EXEC_PATH=$G GIT_TEMPLATE_DIR=$T/none GIT_EDITOR=true; mkdir $T/none; cd $T
git() { $G/git "$@"; }
for op in rebase merge; do
 echo "--- git $op --autostash"
 rm -rf r; git init -q -b main r; cd r; git config user.name a; git config user.email a@example.com; git config gc.auto 0
 echo base > f; echo notes > notes; git add .; git commit -qm base; git switch -qc topic; echo topic > f; git commit -qam topic
 git switch -q main; echo main > f; git commit -qam main; git switch -q topic; echo "my work of today" >> notes
 git $op --autostash main >/dev/null 2>&1
 if [ $op = rebase ]; then s=$(cat .git/rebase-merge/autostash); else s=$(git rev-parse MERGE_AUTOSTASH); fi
 git gc -q; echo "day 1, git gc:  stash commit $(git cat-file -e $s 2>/dev/null && echo there || echo DELETED), packs: $(ls .git/objects/pack/*.mtimes 2>/dev/null | wc -l) cruft"
 sleep 2; git -c gc.pruneExpire=1.second.ago gc -q   # stands for "two weeks later"
 echo "day 15, git gc: stash commit $(git cat-file -e $s 2>/dev/null && echo there || echo DELETED)"
 echo merged > f; git add f; if [ $op = rebase ]; then git rebase --continue 2>&1 | tail -3; else git commit -qm m 2>&1 | tail -3; fi
 echo "notes now: $(tr '\n' '|' < notes)"; cd ..
done; rm -rf $T
