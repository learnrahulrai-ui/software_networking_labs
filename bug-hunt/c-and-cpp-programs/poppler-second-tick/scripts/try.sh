#!/bin/bash
# Fills the form in the real document viewer with the mouse, on a screen of its own, saves it and draws the saved file.
# Ubuntu 26.04: apt install papers poppler-utils mupdf-tools python3-reportlab python3-pikepdf xvfb xdotool openbox dbus-x11 imagemagick
# usage: ./try.sh yesno|tick     With another poppler: LP=/path/to/build:/path/to/build/glib ./try.sh yesno
# The mouse positions fit a screen of 900 x 900. Look at the pictures in ./out if a click misses.
CASE=$1; HERE=$(cd "$(dirname "$0")" && pwd); O=$HERE/out; T=$(mktemp -d); mkdir -p "$O"
export HOME=$T/home XDG_RUNTIME_DIR=$T/run LANG=C.UTF-8 DISPLAY=:86 GSK_RENDERER=cairo; mkdir -p "$HOME"; mkdir -m 700 "$XDG_RUNTIME_DIR"
python3 "$HERE/form.py" "$T/form.pdf" $CASE || exit 1
Xvfb :86 -screen 0 900x900x24 >/dev/null 2>&1 & XV=$!; sleep 1; eval "$(dbus-launch --sh-syntax)"; openbox >/dev/null 2>&1 & sleep 1
trap 'kill $PA $XV $DBUS_SESSION_BUS_PID 2>/dev/null' EXIT
LD_LIBRARY_PATH=$LP papers "$T/form.pdf" >/dev/null 2>&1 & PA=$!; sleep 7
click() { xdotool mousemove $1 $2; sleep .3; xdotool click 1; sleep 1; }
click 324 299                                       # copy 1: Yes, or "I agree"
if [ $CASE = yesno ]; then click 447 299; else click 324 299; fi       # copy 1: change it to No, or take the tick away
import -window root "$O/$CASE-screen.png"
xdotool key ctrl+s; sleep 1.5; xdotool key ctrl+a; xdotool type "$T/filled.pdf"; sleep .5; xdotool key Return; sleep 2
python3 -c '
import sys, pikepdf
q = pikepdf.open(sys.argv[1]); f = q.Root.AcroForm.Fields[0]
print("value of the field:", str(f.V)[1:], "| pictures:", *[str(k.AS)[1:] for k in f.Kids])' "$T/filled.pdf"
pdftoppm -r 80 -png "$T/filled.pdf" "$T/p"; mutool draw -q -r 80 -o "$T/m%d.png" "$T/filled.pdf" 2>/dev/null
convert "$T/p-1.png" "$T/p-2.png" +append "$O/$CASE-saved-file.png"; convert "$T/m1.png" "$T/m2.png" +append "$O/$CASE-saved-file-mupdf.png"
