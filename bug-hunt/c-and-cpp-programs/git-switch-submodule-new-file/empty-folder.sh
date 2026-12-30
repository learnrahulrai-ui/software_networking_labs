#!/bin/bash
# usage: empty-folder.sh <folder of a built git, or - for the installed one>
G=$1; export HOME=/nonexistent GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@example.com GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@example.com GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=protocol.file.allow GIT_CONFIG_VALUE_0=always GIT_CONFIG_KEY_1=init.defaultBranch GIT_CONFIG_VALUE_1=main
[ "$G" = - ] || export PATH=$G:$PATH GIT_EXEC_PATH=$G GIT_TEMPLATE_DIR=$G/templates/blt
git version
make_repo() { # main: lib at v2, which has notes.txt. topic: lib at v1. none: no lib at all.
  T=$(mktemp -d); cd "$T"; git init -q lib; (cd lib; echo 1 > code.c; git add .; git commit -qm v1; echo "from the library" > notes.txt; echo 2 >> code.c; git add .; git commit -qm v2)
  git init -q app; cd app; echo app > app.c; git add .; git commit -qm app; git branch none; git submodule --quiet add "$T/lib" lib; git commit -qm "lib v2"; git checkout -q -b topic; git -C lib checkout -q HEAD~1; git commit -qam "lib v1"; }
end() { echo "$1 | exit code $2 | lib/notes.txt: $(cat lib/notes.txt 2>&1)"; [ -n "$3" ] && echo "$3" | head -4 | sed 's/^/      Git says: /'; cd /; rm -rf "$T"; }
make_repo; echo "my own notes" > lib/notes.txt; o=$(git -C lib checkout master 2>&1 || git -C lib checkout main 2>&1); end "A. in the submodule itself: git checkout main" $? "$o"
make_repo; echo "my own notes" > lib/notes.txt; o=$(git switch --recurse-submodules main 2>&1); end "B. new file in lib, git switch --recurse-submodules main" $? "$o"
make_repo; echo "my own notes" > lib/notes.txt; o=$(git switch main 2>&1; git submodule update 2>&1); end "C. new file in lib, git switch main, git submodule update" $? "$o"
make_repo; echo "my own notes" > lib/notes.txt; o=$(git merge --no-edit --recurse-submodules main 2>&1 || git -c submodule.recurse=true pull -q --no-rebase . main 2>&1); end "D. new file in lib, git pull with submodule.recurse=true" $? "$o"
make_repo; git submodule --quiet deinit -f lib; echo "my own notes" > lib/notes.txt; git checkout -q main;  o=$(git submodule update --init 2>&1); end "E. empty lib folder, my file in it, git submodule update --init" $? "$o"
make_repo; git checkout -q main; git clone -q "$T/app" "$T/app2" ; cd "$T/app2"; git checkout -q main 2>/dev/null; echo "my own notes" > lib/notes.txt; o=$(git submodule update --init 2>&1); end "F. fresh clone, lib folder empty, my file in it, git submodule update --init" $? "$o"
make_repo; git checkout -q --recurse-submodules none 2>/dev/null; mkdir -p lib; echo "my own notes" > lib/notes.txt; o=$(git switch --recurse-submodules main 2>&1); end "G. branch without lib, my lib/notes.txt, git switch --recurse-submodules main" $? "$o"
make_repo; git checkout -q --recurse-submodules none 2>/dev/null; mkdir -p lib; echo "my own notes" > lib/notes.txt; o=$(git switch main 2>&1; git submodule update 2>&1); end "H. branch without lib, my lib/notes.txt, git switch main, git submodule update" $? "$o"
