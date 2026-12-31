#!/bin/bash
# Types into the real GNOME Text Editor while another program writes the same file. Own screen, own empty home.
# Ubuntu 26.04: apt install gnome-text-editor xvfb xdotool openbox dbus-x11 imagemagick
# usage: ./try.sh typing|still|closed [program]
#   typing: go on typing after the warning. still: leave the keyboard alone (the warning stays). closed: the editor goes down with unsaved text
CASE=$1; PROG=${2:-gnome-text-editor}; HERE=$(cd "$(dirname "$0")" && pwd); O=$HERE/out; T=$(mktemp -d); F=$T/shopping.txt; mkdir -p "$O"
export HOME=$T/home XDG_RUNTIME_DIR=$T/run LANG=C.UTF-8 DISPLAY=:87 GSK_RENDERER=cairo; mkdir -p "$HOME"; mkdir -m 700 "$XDG_RUNTIME_DIR"
Xvfb :87 -screen 0 900x700x24 >/dev/null 2>&1 & XV=$!; sleep 1; eval "$(dbus-launch --sh-syntax)"; openbox >/dev/null 2>&1 & sleep 1
trap 'kill $ED $XV $DBUS_SESSION_BUS_PID 2>/dev/null' EXIT
shot() { import -window root "$O/$CASE-$1.png"; }
printf 'milk\nbread\n' > "$F"; $PROG "$F" >/dev/null 2>&1 & ED=$!; sleep 4
xdotool mousemove 450 260; xdotool key ctrl+Home; xdotool type "eggs "; sleep 6                 # unsaved text, the draft is kept after 3 seconds
if [ $CASE = closed ]; then kill -TERM $ED; wait $ED 2>/dev/null; sleep 1; fi
echo "call the doctor at 9" >> "$F"; echo "== the file, with the line of the other program"; cat "$F"; sleep 2
if [ $CASE = closed ]; then $PROG >/dev/null 2>&1 & ED=$!; sleep 4; fi
shot 1-after-the-other-program
[ $CASE = typing ] && xdotool type "and "; sleep 6; shot 2-before-save
xdotool key ctrl+s; sleep 2; echo "== the file after Save"; cat "$F"
