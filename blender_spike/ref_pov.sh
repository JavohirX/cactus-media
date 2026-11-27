#!/bin/bash
# POV-Ray reference frames of shot C (frames 265-384) for the side-by-side with Blender.
# usage: [OUT=/cygdrive/d/.../dir] ref_pov.sh WIDTH HEIGHT AA(0|1) frame...   -> $OUT/p<frame>.png
# default OUT = blender_spike/ref_pov (the 480x270 references that sheet.py reads)
export PATH=/cygdrive/d/source/pov-ray/povray-cli/bin:$PATH
INC=/cygdrive/d/source/pov-ray/povray-cli/share/povray-3.8/include
W=$1; H=$2; AA=$3; shift 3
cd /cygdrive/d/source/pov-ray/not_yet
OUT=${OUT:-/cygdrive/d/source/pov-ray/blender_spike/ref_pov}
mkdir -p "$OUT"
AAFLAG=-A; [ "$AA" = "1" ] && AAFLAG=+A0.08
for f in "$@"; do
  s=$(date +%s%N)
  nice -n 15 povray film.ini +WT${WT:-4} +W$W +H$H $AAFLAG +SF$f +EF$f +O$OUT/p +L$INC -V > $OUT/log_$f.txt 2>&1 \
    || { echo "frame $f FAILED"; exit 1; }
  e=$(date +%s%N)
  echo "POV frame $f ${W}x${H} aa=$AA seconds=$(( (e - s) / 10000000 ))e-2"
done
