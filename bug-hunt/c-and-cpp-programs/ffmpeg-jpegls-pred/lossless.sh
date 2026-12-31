#!/bin/bash
# usage: lossless.sh [ffmpeg]     makes 1 test picture, writes it as JPEG-LS with each -pred, reads it back, counts changed bytes
F=${1:-ffmpeg}; W=$(mktemp -d); cd "$W" || exit 1; $F -version | head -1
for f in gray rgb24; do for p in "" left plane median; do
  $F -v error -y -f lavfi -i testsrc2=s=640x480 -frames:v 1 -pix_fmt $f -c:v rawvideo in.nut; $F -v error -y -i in.nut -c:v jpegls ${p:+-pred $p} out.nut
  $F -v error -y -i in.nut -f rawvideo in.raw; $F -v error -y -i out.nut -f rawvideo out.raw
  python3 -c "
a, b = open('in.raw', 'rb').read(), open('out.raw', 'rb').read(); d = [abs(x - y) for x, y in zip(a, b)]
print(f'$f  -pred ${p:-(not given)}: {sum(x > 0 for x in d)} of {len(a)} bytes changed, by at most {max(d)}')"
done; done; rm -rf "$W"
