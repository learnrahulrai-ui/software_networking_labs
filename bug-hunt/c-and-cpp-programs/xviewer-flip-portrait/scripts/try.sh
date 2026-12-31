#!/bin/bash
# Real keys in the real picture viewer, on a screen without a monitor.
# usage: try.sh xviewer|eom|eog  1..8  flip|turn  [prefix of an own build]
#   1..8  the orientation mark in the photo. Phones held upright write 6 (or 8). Mirrored selfies have 2, 4, 5 or 7
#   flip  Edit, Flip Horizontal (eog has no menu entry for it)
#   turn  Rotate Clockwise, Ctrl+R
# needs: the viewer, xvfb openbox dbus-x11 xdotool imagemagick exiftool. Pictures land in the folder that is printed.
P=$1; OR=$2; W=$3; T=$(mktemp -d)
[ -n "$4" ] && export PATH=$4/bin:$PATH LD_LIBRARY_PATH=$(echo "$4"/lib/*-linux-gnu):$4/lib XDG_DATA_DIRS=$4/share:/usr/local/share:/usr/share
export HOME=$T/home XDG_RUNTIME_DIR=$T/run LANG=C.UTF-8 DISPLAY=:$((100 + RANDOM % 900))
mkdir -p "$HOME" "$T/p"; mkdir -m 700 "$XDG_RUNTIME_DIR"
Xvfb $DISPLAY -screen 0 900x700x24 >/dev/null 2>&1 & XV=$!; sleep 1
eval "$(dbus-launch --sh-syntax)"; openbox >/dev/null 2>&1 & sleep 1
trap 'kill $ED $XV $DBUS_SESSION_BUS_PID 2>/dev/null' EXIT
n=0; shot() { n=$((n+1)); import -window root "$T/$n-$1.png"; }

# a face, 640x480: seen upright it has a hat (red) on top and a mole (blue) on the right cheek
F=$T/p/selfie.jpg; case $OR in 6|7) TURN=-90;; 8|5) TURN=90;; 3|4) TURN=180;; *) TURN=0;; esac
case $OR in 1|2|3|4) S=640x480; C=320,250;; *) S=480x640; C=240,340;; esac
X=${C%,*}; Y=${C#*,}
convert -size $S xc:skyblue -fill bisque -draw "circle $X,$Y $((X+150)),$Y" -fill black -draw "circle $((X-55)),$((Y-40)) $((X-43)),$((Y-40))" \
  -draw "circle $((X+55)),$((Y-40)) $((X+67)),$((Y-40))" -fill red -draw "rectangle $((X-110)),$((Y-215)) $((X+110)),$((Y-140))" \
  -fill none -stroke brown -strokewidth 8 -draw "arc $((X-60)),$((Y+20)) $((X+60)),$((Y+90)) 20,160" -stroke none -fill blue -draw "circle $((X+95)),$((Y+45)) $((X+105)),$((Y+45))" "$T/upright.png"
M=; case $OR in 2|4|5|7) M=-flop;; esac
convert "$T/upright.png" $M -rotate $TURN +repage -quality 92 "$F"
exiftool -q -overwrite_original -n -Orientation="$OR" "$F"; cp "$F" "$T/before.jpg"

$P "$F" >"$T/log" 2>&1 & ED=$!; sleep 6; xdotool mousemove 450 350 click 1; sleep .7; shot open
if [ "$W" = flip ]; then xdotool key alt+e; sleep .7; xdotool key h; A=-flop; else xdotool key ctrl+r; A="-rotate 90"; fi
sleep 1.5; shot changed; xdotool key ctrl+s; sleep 2.5; kill $ED; sleep .5
$P "$F" >>"$T/log" 2>&1 & ED=$!; sleep 5; shot opened-again

convert "$F" -auto-orient +repage "$T/got.png"; got="something else"; best=0.1
for r in "" "-flop" "-flip" "-rotate 90" "-rotate 180" "-rotate 270"; do   # which change is nearest to the saved file
  convert "$T/before.jpg" -auto-orient $r +repage "$T/w.png"
  D=$(compare -metric RMSE "$T/w.png" "$T/got.png" null: 2>&1 | sed 's/.*(\(.*\))/\1/')
  if [ "$(echo "$D $best" | awk '$1 ~ /^[0-9.e-]+$/ && $1+0 < $2+0 {print 1}')" = 1 ]; then best=$D; got="${r:-not changed}"; fi
done
echo "$P, mark $OR: on the screen $A, in the file $got  $([ "$got" = "$A" ] && echo right || echo WRONG)"
echo "pictures: $T"
