#!/bin/bash
# Headless render + encode:  bash render.sh <scene.ini> <frames_dir> <fps> <out.mp4>
#   e.g.  bash render.sh cartoon.ini frames_cartoon 24 bloop_cartoon.mp4
# Run from the Cygwin shell (C:\cygwin64\bin\bash.exe -l).
set -euo pipefail

INI=$1; FRAMES=$2; FPS=$3; OUT=$4
ROOT=/cygdrive/d/source/pov-ray
POVRAY=$ROOT/povray-cli/bin/povray
INC=$ROOT/povray-cli/share/povray-3.8/include
FFMPEG="/cygdrive/d/Program Files/ffmpeg/ffmpeg-7.1.1-essentials_build/bin/ffmpeg"

cd "$ROOT"
mkdir -p "$FRAMES"
"$POVRAY" "$INI" +L"$INC" -D -V

# frames are named <base>NNN.png; pick the first one to get the pattern
FIRST=$(ls "$FRAMES"/*.png | head -1)
BASE=$(basename "$FIRST" | sed -E 's/[0-9]+\.png$//')
DIGITS=$(basename "$FIRST" | sed -E 's/^.*[^0-9]([0-9]+)\.png$/\1/' | tr -d '\n' | wc -c)

"$FFMPEG" -y -loglevel error -framerate "$FPS" -i "$FRAMES/${BASE}%0${DIGITS}d.png" \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -movflags +faststart "$OUT"
echo "wrote $ROOT/$OUT"
