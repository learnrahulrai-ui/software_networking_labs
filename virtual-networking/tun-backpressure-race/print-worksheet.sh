#!/usr/bin/env sh
set -eu
command -v pandoc >/dev/null 2>&1 || {
    echo "pandoc is required" >&2
    exit 1
}
command -v xelatex >/dev/null 2>&1 || {
    echo "xelatex is required (install texlive-xetex)" >&2
    exit 1
}
pandoc worksheet.md \
    --pdf-engine=xelatex \
    -V papersize:a4 \
    -V geometry:landscape,margin=0.35in \
    -V fontsize=7pt \
    -V monofont="DejaVu Sans Mono" \
    -o worksheet.pdf
