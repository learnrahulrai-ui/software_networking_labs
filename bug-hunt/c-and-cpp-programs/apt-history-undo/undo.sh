#!/bin/bash
# usage: undo.sh <apt build folder, or - for the installed apt>     needs root, works in its own small folder
# Three small packages in an own archive: "tool" needs "lib". "other" stands alone.
W=$(mktemp -d /tmp/undo.XXXX); B=$1; export LC_ALL=C DEBIAN_FRONTEND=noninteractive APT_CONFIG=$W/apt.conf
if [ "$B" = - ]; then apt=apt; M=/usr/lib/apt/methods; else B=$(realpath "$B"); export LD_LIBRARY_PATH=$B/apt-pkg:$B/apt-private; apt=$B/cmdline/apt; M=$B/methods; fi
mkdir -p $W/repo $W/root/{var/lib/dpkg/{info,updates},var/lib/apt/lists/partial,var/cache/apt/archives/partial,var/log/apt,etc/apt/{preferences.d,apt.conf.d}}
touch $W/root/var/lib/dpkg/{status,available}; echo "deb [trusted=yes] file:$W/repo ./" > $W/root/etc/apt/sources.list
cat > $W/apt.conf <<C
Dir "$W/root"; Dir::State "$W/root/var/lib/apt/"; Dir::Cache "$W/root/var/cache/apt/"; Dir::Etc "$W/root/etc/apt/"; Dir::Log "$W/root/var/log/apt/";
Dir::State::status "$W/root/var/lib/dpkg/status"; Dir::Bin::methods "$M"; Dir::Bin::dpkg "/usr/bin/dpkg"; APT::Architecture "amd64"; APT::Architectures {"amd64";};
DPkg::Options {"--root=$W/root"; "--force-not-root"; "--force-bad-path"; "--force-unsafe-io"; "--log=/dev/null";}; Dpkg::Use-Pty "false"; DPkg::Path "";
APT::Sandbox::User "root"; APT::Get::Assume-Yes "true"; APT::Color "0"; Acquire::Languages "none"; Binary::apt::Pager "false";
C
deb() { d=$W/$1; mkdir -p $d/DEBIAN $d/usr/share/$1; echo $2 > $d/usr/share/$1/f; printf "Package: $1\nVersion: $2\nArchitecture: amd64\nMaintainer: x <x@example.org>\n${3:+Depends: $3\n}Description: test\n" > $d/DEBIAN/control; dpkg-deb -Znone --root-owner-group -b $d $W/repo/$1_$2.deb > /dev/null; }
index() { (cd $W/repo; for f in *.deb; do dpkg-deb -f $f; echo "Filename: ./$f"; echo "Size: $(stat -c %s $f)"; echo "SHA256: $(sha256sum < $f | cut -d' ' -f1)"; echo; done > Packages); $apt update > /dev/null 2>&1; }
have() { awk '/^Package:/{p=$2} /^Status:.* installed/{i=1} /^Version:/{if(i) printf "%s=%s ", p, $2; i=0}' $W/root/var/lib/dpkg/status; echo; }
run() { echo "\$ apt $*"; $apt "$@" > $W/out 2>&1; r=$?; sed -n '/^REMOVING:/,/^$/p;/^DOWNGRADING:/,/^$/p;/^Error:/p;/^E:/p' $W/out | grep . | sed 's/^/      /'; echo "   exit $r, installed: $(have)"; sleep 1.1; }
last() { $apt history-list 2>/dev/null | awk '$1 ~ /^[0-9]+$/ {if ($1 > m) m = $1} END {print m + 0}'; }
deb lib 1; deb tool 1 lib; deb other 1; index; $apt --version 2>/dev/null
echo "--- 1. undo a reinstall"; run install tool other; run reinstall lib; run history-undo $(last)
echo "--- 2. undo an upgrade, then redo it"; run install tool; deb other 2; index; run upgrade; n=$(last); run history-undo $n --allow-downgrades; run history-redo $n --allow-downgrades
echo "--- 3. go back to an earlier time"; run install --allow-downgrades other=1; n=$(last); run reinstall lib; run upgrade; run history-rollback $n --allow-downgrades
rm -rf $W
