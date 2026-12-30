#!/bin/bash
# check-models.sh path/to/tla2tools.jar : runs every model with and without its fix
J=$(readlink -f "$1"); R=$(cd "$(dirname "$0")/.." && pwd)
one() { # dir module name expected "constants"
 local w; w=$(mktemp -d); cp "$R/$1/model/$2.tla" "$w"; { echo "SPECIFICATION Spec"; echo "INVARIANT ${INV:-SyncedDataIsThere}"; echo "CHECK_DEADLOCK FALSE"; printf "$5"; } > "$w/$2.cfg"
 (cd "$w" && java -cp "$J" tlc2.TLC -workers 1 "$2.tla" > out 2>&1)
 local g=broken; grep -q "No error has been found" "$w/out" && g=holds; grep -q "is violated" "$w/out" && g=fails
 echo "$2 | $3 | want $4 | got $g | $(grep -o '[0-9]* distinct states' "$w/out" | tail -1)"; [ "$g" = fails ] && [ -n "$TRACE" ] && grep -E "^State|^/.*=" "$w/out"; rm -rf "$w"; }
c=cached-volume-loses-saves; m=moved-volume-loses-saves
one $c CopyForget "known bug, thin before Dec 2019" fails 'CONSTANTS Mode="thin" SaveFirst=FALSE\n'
one $c CopyForget "known bug, with its fix" holds 'CONSTANTS Mode="thin" SaveFirst=TRUE\n'
one $c CopyForget "cached volume today" fails 'CONSTANTS Mode="cache" SaveFirst=FALSE\n'
one $c CopyForget "cached volume, save first" holds 'CONSTANTS Mode="cache" SaveFirst=TRUE\n'
one $m StaleFlag "safe disk to safe disk" holds 'CONSTANTS DiskA="safe" DiskB="safe" TellTop=FALSE\n'
one $m StaleFlag "volatile disk to safe disk" holds 'CONSTANTS DiskA="volatile" DiskB="safe" TellTop=FALSE\n'
one $m StaleFlag "safe disk to volatile disk, today" fails 'CONSTANTS DiskA="safe" DiskB="volatile" TellTop=FALSE\n'
one $m StaleFlag "safe disk to volatile disk, top is told" holds 'CONSTANTS DiskA="safe" DiskB="volatile" TellTop=TRUE\n'
r=raid5-parity-goes-wrong; INV=QuietCanBeRebuilt
one $r HoldStill "known danger, nobody tells the file" fails 'CONSTANTS Reader="never" RefuseIfMounted=FALSE\n'
one $r HoldStill "before Sep 2020, asked each time" holds 'CONSTANTS Reader="live" RefuseIfMounted=FALSE\n'
one $r HoldStill "today, asked once at mount" fails 'CONSTANTS Reader="mount" RefuseIfMounted=FALSE\n'
one $r HoldStill "today, refused while mounted" holds 'CONSTANTS Reader="mount" RefuseIfMounted=TRUE\n'
r=raid10-paused-grow-reads-wrong-place; INV=ReadsAreRight
one $r HalfMoved "model check: always the old place" fails 'CONSTANTS Last=2 Judge="none" Restart=FALSE\n'
one $r HalfMoved "RAID 10 today, a pause" fails 'CONSTANTS Last=2 Judge="worker" Restart=FALSE\n'
one $r HalfMoved "judge by progress, as RAID 5 does" holds 'CONSTANTS Last=2 Judge="progress" Restart=TRUE\n'
r=lvm-raid-reshape-loses-writes; INV=ReadsAreRight
one $r TwoTables "LVM today: load, move on, take over" fails 'CONSTANTS Last=2 LookAgain=FALSE StopFirst=FALSE\n'
one $r TwoTables "look again when taking over" holds 'CONSTANTS Last=2 LookAgain=TRUE StopFirst=FALSE\n'
one $r TwoTables "stop the mover before the load" holds 'CONSTANTS Last=2 LookAgain=FALSE StopFirst=TRUE\n'
r=defrag-kills-database; INV=HealthyDiskNoAbort
one $r TwoFinishLines "known bug, truncate before Nov 2026" fails 'CONSTANTS WaitFor="nothing"\n'
one $r TwoFinishLines "defragment today" fails 'CONSTANTS WaitFor="extent"\n'
one $r TwoFinishLines "wait for the whole direct write" holds 'CONSTANTS WaitFor="write"\n'
r=old-disks-come-back-after-grow; INV=NothingGoesBack
one $r WhoIsNewest "model check: first disk wins" fails 'CONSTANTS Rule="first" MayGrow=FALSE\n'
one $r WhoIsNewest "mdadm today, swap without a grow" holds 'CONSTANTS Rule="mismatch" MayGrow=FALSE\n'
one $r WhoIsNewest "mdadm today, swap and grow" fails 'CONSTANTS Rule="mismatch" MayGrow=TRUE\n'
one $r WhoIsNewest "newer count wins, swap and grow" holds 'CONSTANTS Rule="count" MayGrow=TRUE\n'
r=split-mirror-called-in-sync; INV=InSyncMeansEqual
one $r TwoHalves "known bug, before Aug 2006" fails 'CONSTANTS CountsAlone=FALSE BothMayRun=FALSE Rule="count"\n'
one $r TwoHalves "since 2006, one half ran alone" holds 'CONSTANTS CountsAlone=TRUE BothMayRun=FALSE Rule="count"\n'
one $r TwoHalves "today, both halves ran alone" fails 'CONSTANTS CountsAlone=TRUE BothMayRun=TRUE Rule="count"\n'
one $r TwoHalves "ask the coming half who it saw" holds 'CONSTANTS CountsAlone=TRUE BothMayRun=TRUE Rule="members"\n'
