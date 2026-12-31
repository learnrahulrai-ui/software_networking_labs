#!/bin/bash
# Ubuntu 26.04: apt install gimp python3-gi gir1.2-gimp-3.0        usage: try.sh [gimp-console]
D=$(cd "$(dirname "$0")" && pwd); export DIR=$(mktemp -d) OUT; OUT=$DIR/result; export HOME=$DIR
"${1:-gimp-console}" -idc --batch-interpreter=python-fu-eval -b "exec(open('$D/photo.py').read())" --quit > "$DIR/log" 2>&1
cat "$OUT"; cp "$DIR"/photo-out.* /tmp/ 2>/dev/null; rm -rf "$DIR"
