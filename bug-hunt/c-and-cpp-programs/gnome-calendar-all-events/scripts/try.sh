#!/bin/bash
# Shows the problems in the real program, on a screen of its own, with an empty home of its own.
# Ubuntu 26.04: apt install gnome-calendar gir1.2-ecal-2.0 python3-gi xvfb xdotool openbox dbus-x11 imagemagick
# usage: ./try.sh trip|lesson|exam|yoga|two-weeks [program]
# The mouse positions fit a screen of 1280 x 900 and December 2026 / January 2027. Look at the pictures in ./out if a step misses.
CASE=$1; PROG=${2:-gnome-calendar}; HERE=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); mkdir -p "$HERE/out"
export HOME=$T/home XDG_RUNTIME_DIR=$T/run TZ=Europe/Berlin LANG=C.UTF-8 DISPLAY=:77 GSK_RENDERER=cairo
mkdir -p "$HOME"; mkdir -m 700 "$XDG_RUNTIME_DIR"
Xvfb :77 -screen 0 1280x900x24 >/dev/null 2>&1 & XV=$!; sleep 1
eval "$(dbus-launch --sh-syntax)"; openbox >/dev/null 2>&1 & sleep 1
trap 'kill $CAL $XV $DBUS_SESSION_BUS_PID 2>/dev/null' EXIT
python3 "$HERE/calendar.py" add "$HERE/$CASE.ics" >/dev/null; $PROG >/dev/null 2>&1 & CAL=$!; sleep 12
click() { xdotool mousemove $1 $2 click 1; sleep 1.3; }; key() { xdotool key $1; sleep .4; }
shot() { import -window root "$HERE/out/$CASE-$1.png"; }
echo "== before"; python3 "$HERE/calendar.py" show; shot before
case $CASE in
  trip)   click 300 268; click 445 167; xdotool type "Goa trip"; sleep .5; click 948 71; shot question; click 640 425;;    # All Events
  lesson) click 420 423; click 591 322; click 500 464; key ctrl+a; xdotool type "14:00"; key Return
          click 500 585; key ctrl+a; xdotool type "15:00"; key Return; click 948 71; shot question
          click 640 ${SUBSEQUENT_Y:-481};;                                    # Subsequent Events (451 in the newest version)
  exam)   click 420 423; click 591 322; xdotool type "Guitar lesson"; sleep .5; click 948 71; shot question; click 640 481;;  # Subsequent Events
  yoga)   click 580 267; click 772 167; xdotool type "Yoga class"; sleep .5; click 948 71; shot question; click 640 425;;  # All Events
  two-weeks) click 420 423; click 591 322; xdotool type "Team call"; sleep .5; click 948 71; shot question; click 640 425;;  # All Events
esac
sleep 2; echo "== after"; python3 "$HERE/calendar.py" show; shot after
