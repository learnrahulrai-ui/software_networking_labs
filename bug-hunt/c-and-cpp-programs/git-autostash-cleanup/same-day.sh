#!/bin/bash
# usage: now.sh <git-dir>  Same day, no waiting: which clean-up commands delete the work saved by --autostash?
G=$1; T=$(mktemp -d); export HOME=$T GIT_EXEC_PATH=$G GIT_TEMPLATE_DIR=$T/none GIT_EDITOR=true; mkdir $T/none; cd $T
git() { $G/git "$@"; }
for op in rebase merge; do for c in "gc --prune=now" "gc --aggressive --prune=now" "prune" "repack -adq" "maintenance run" ; do
 rm -rf r; git init -q -b main r; cd r; git config user.name a; git config user.email a@example.com; git config gc.auto 0
 echo base > f; echo notes > notes; git add .; git commit -qm base; git switch -qc topic; echo topic > f; git commit -qam topic
 git switch -q main; echo main > f; git commit -qam main; git switch -q topic; echo "my work of today" >> notes
 git $op --autostash main >/dev/null 2>&1
 if [ $op = rebase ]; then s=$(cat .git/rebase-merge/autostash); else s=$(git rev-parse MERGE_AUTOSTASH); fi
 git $c >/dev/null 2>&1; a=$(git cat-file -e $s 2>/dev/null && echo there || echo DELETED)
 rm -rf ../r2; cp -r . ../r2
 # same, but the stash was already packed once by an ordinary clean-up
 printf '%-7s %-28s first run: %-8s' $op "$c" $a
 if [ $a = there ]; then git gc -q; git $c >/dev/null 2>&1; printf ' after one plain gc: %s' $(git cat-file -e $s 2>/dev/null && echo there || echo DELETED); fi; echo; cd ..
done; done; rm -rf $T
