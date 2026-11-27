#!/bin/bash
# THE SEED - full render: colour pass (AA, 1920x1080) then depth pass (16-bit, no AA).
# Resumable: each pass restarts at its last existing frame (which may be half written).
# Run from Cygwin:  bash render_all.sh            (both passes)
#                   bash render_all.sh depth      (depth pass only)
export PATH=/cygdrive/d/source/pov-ray/povray-cli/bin:$PATH
INC=/cygdrive/d/source/pov-ray/povray-cli/share/povray-3.8/include
cd /cygdrive/d/source/pov-ray/not_yet
mkdir -p frames_color frames_depth

start_of() {  # first frame to (re)render in a frame folder
  local n=$(ls "$1" 2>/dev/null | wc -l)
  [ "$n" -lt 1 ] && n=1
  echo "$n"
}

if [ "$1" != "depth" ]; then
  S=$(start_of frames_color)
  if [ "$S" -lt 1440 ] || [ ! -s frames_color/c1440.png ]; then
    echo "colour pass from frame $S  $(date +%T)"
    povray film.ini +SF$S +L$INC -V > log_color.txt 2>&1 || { echo "colour pass FAILED"; tail -20 log_color.txt; exit 1; }
  fi
  echo "colour pass done  $(date +%T)"
fi
S=$(start_of frames_depth)
if [ "$S" -lt 1440 ] || [ ! -s frames_depth/d1440.png ]; then
  echo "depth pass from frame $S  $(date +%T)"
  povray film.ini Declare=PASS=1 -A File_Gamma=1.0 Bits_Per_Color=16 +Oframes_depth/d +SF$S +L$INC -V > log_depth.txt 2>&1 || { echo "depth pass FAILED"; tail -20 log_depth.txt; exit 1; }
fi
echo "depth pass done   $(date +%T)"
