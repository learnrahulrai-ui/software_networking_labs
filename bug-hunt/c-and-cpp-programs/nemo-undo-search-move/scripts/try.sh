#!/bin/bash
# Real keys in the real file manager, on a screen without a monitor.
# usage: try.sh search|merge nemo|caja [prefix of an own build]
#   search   search, select all results, cut, paste into another folder, Undo
#   merge    move a folder onto a folder with the same name, Merge, Undo
# needs: nemo or caja, xvfb openbox dbus-x11 xdotool imagemagick. Pictures land in the folder that is printed.
C=$1; P=${2:-nemo}; T=$(mktemp -d)
[ -n "$3" ] && export PATH=$3/bin:$PATH LD_LIBRARY_PATH=$(echo "$3"/lib/*-linux-gnu):$3/lib XDG_DATA_DIRS=$3/share:/usr/local/share:/usr/share
export HOME=$T/home XDG_RUNTIME_DIR=$T/run LANG=C.UTF-8 DISPLAY=:$((100 + RANDOM % 400))
mkdir -p "$HOME"; mkdir -m 700 "$XDG_RUNTIME_DIR"
Xvfb $DISPLAY -screen 0 1100x760x24 >/dev/null 2>&1 & XV=$!; sleep 1
eval "$(dbus-launch --sh-syntax)"; openbox >/dev/null 2>&1 & sleep 1
trap 'kill $ED $XV $DBUS_SESSION_BUS_PID 2>/dev/null' EXIT
n=0; shot() { n=$((n+1)); import -window root "$T/$n-$1.png"; }
click() { xdotool mousemove "$1" "$2" click 1; sleep .5; }
key() { xdotool key "$1"; sleep .5; }
go() { key ctrl+l; key ctrl+a; xdotool type "$1"; key Return; sleep 1.5; }
list() { echo "-- $1"; (cd "$T/files"; find . -type f | sort); }

mkdir -p "$T/files/pictures/2024 Goa" "$T/files/pictures/2025 Shimla" "$T/files/pictures/family" "$T/files/album"; cd "$T/files" || exit 1
echo g > "pictures/2024 Goa/beach-1.txt"; echo s > "pictures/2025 Shimla/snow-1.txt"; echo f > pictures/family/grandma-1.txt
if [ "$C" = merge ]; then mkdir -p "album/pictures/2024 Goa"; echo o > "album/pictures/2024 Goa/old.txt"; fi
$P "$T/files" >"$T/log" 2>&1 & ED=$!; sleep 6; click 800 600
list "at the start"
if [ "$C" = search ]; then
  go "$T/files/pictures"; click 800 600; key ctrl+f; sleep .5; xdotool type "1.txt"; key Return; sleep 3; click 850 630; key ctrl+a; shot found
else
  xdotool type "pictures"; sleep 1; key Escape
fi
key ctrl+x; go "$T/files/album"; click 800 600; key ctrl+v; sleep 2; shot pasted
if [ "$C" = merge ]; then key Return; sleep 2; key Return; sleep 2; click 700 620; fi   # Merge, 2 times
list "after the move"
key ctrl+z; sleep 3; list "after Undo"
if [ "$C" = search ]; then go "$T/files/pictures/2024 Goa"; else go "$T/files"; fi; shot undone
key ctrl+shift+z; key ctrl+y; sleep 3; list "after Redo"
echo "pictures: $T"
