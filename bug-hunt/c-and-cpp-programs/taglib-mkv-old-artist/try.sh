#!/bin/bash
# Ubuntu 26.04: apt install ffmpeg python3 vlc-bin vlc-plugin-base
# usage: try.sh            uses the system's TagLib
#        LD_LIBRARY_PATH=folder/with/another/libtag.so.2 try.sh
D=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); cd "$W" || exit 1
for x in mkv webm mka mp3 m4a; do
  case $x in mkv) A="-c:v libx264 -c:a aac";; webm) A="-c:v libvpx -c:a libopus";; mka) A="-c:a libopus";; mp3) A="-c:a libmp3lame";; m4a) A="-c:a aac";; esac
  case $x in mkv|webm) V="-f lavfi -i testsrc2=d=2:s=320x240:r=10";; *) V="";; esac
  env -u LD_LIBRARY_PATH ffmpeg -v error -y -f lavfi -i sine=d=2 $V $A -metadata title=Song -metadata artist=OldArtist -metadata genre=OldGenre -metadata comment=Hello s.$x
  echo "== $x"; python3 "$D/vlc-save.py" s.$x NewArtist NewGenre 2>/dev/null
done; cd /; rm -rf "$W"
