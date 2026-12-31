#!/bin/bash
# Real keys in the real Geany, on a screen without a monitor.
# usage: try.sh CASE [geany program]
#   behind   2 files open, a terminal changes the one behind, then Save All
#   inside   1 file open, the terminal inside Geany changes it, then Ctrl+S
#   front    1 file open, some program changes it while Geany is in front, then Ctrl+S
# needs: geany xvfb openbox dbus-x11 xdotool imagemagick xterm. Pictures land in the folder that is printed.
C=$1; P=${2:-geany}; T=$(mktemp -d)
export HOME=$T/home XDG_RUNTIME_DIR=$T/run LANG=C.UTF-8 DISPLAY=:$((100 + RANDOM % 400))
mkdir -p "$HOME"; mkdir -m 700 "$XDG_RUNTIME_DIR"
Xvfb $DISPLAY -screen 0 900x700x24 >/dev/null 2>&1 & XV=$!; sleep 1
eval "$(dbus-launch --sh-syntax)"; openbox >/dev/null 2>&1 & sleep 1
trap 'kill $ED $XT $XV $DBUS_SESSION_BUS_PID 2>/dev/null' EXIT
n=0; shot() { n=$((n+1)); import -window root "$T/$n-$1.png"; }
click() { xdotool mousemove "$1" "$2" click 1; sleep .4; }
line() { xdotool type "$1"; xdotool key Return; sleep 1; }
made() { grep -q doctor "$F" || { echo "the other program did not write, look at the pictures in $T"; exit 1; }; }
key() { xdotool key "$1"; sleep .3; }

cd "$T" || exit 1; printf 'milk\nbread\n' > shopping.txt; printf 'buy paint\n' > todo.txt
F=todo.txt; [ "$C" = behind ] || F=shopping.txt
if [ "$C" = behind ]; then $P shopping.txt todo.txt >/dev/null 2>&1 & else $P shopping.txt >/dev/null 2>&1 & fi
ED=$!; sleep 5; G=$(xdotool search --onlyvisible --name Geany | head -1); xdotool windowactivate --sync "$G"; sleep .5
if [ "$C" = behind ]; then click 450 330; key ctrl+Home; xdotool type "fix the door "; sleep 1; key ctrl+Page_Up; sleep 1; fi
click 450 330; key ctrl+Home; xdotool type "eggs "; sleep 1; shot typed
W="echo 'call the doctor at 9' >> $F"
case $C in
behind) xterm -geometry 60x8+20+520 >/dev/null 2>&1 & XT=$!; sleep 2
        xdotool windowactivate --sync "$(xdotool search --onlyvisible --class xterm | head -1)"; sleep .5
        line "$W"; line "cat $F"; shot changed; made; click 700 330; sleep 2; key ctrl+shift+s ;;
inside) for i in 1 2 3 4 5; do click 45 570; done; click 500 510; sleep 1   # the tab Terminal at the bottom
        line "cd $T; clear; $W"; line "cat $F"; shot changed; made; click 500 300; sleep 1; key ctrl+s ;;
front)  sh -c "$W"; sleep 1; shot changed; key ctrl+s ;;
*) echo "behind, inside or front"; exit 1 ;;
esac
sleep 2; shot saved
echo "$F on the disk:"; cat $F
grep -q doctor $F && echo "=> the other program's line is still there" || echo "=> LOST: the other program's line"
echo "pictures: $T"
