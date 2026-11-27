#!/bin/bash
# Re-render a frame range of one pass, resuming at the first stale frame
# (missing, or older than film.pov / its anim include).
#   bash render_range.sh color 1 626
#   bash render_range.sh depth 109 626
export PATH=/cygdrive/d/source/pov-ray/povray-cli/bin:$PATH
INC=/cygdrive/d/source/pov-ray/povray-cli/share/povray-3.8/include
cd /cygdrive/d/source/pov-ray/not_yet
PASS=$1; FIRST=$2; LAST=$3
if [ "$PASS" = "depth" ]; then DIR=frames_depth; PRE=d; OPTS="Declare=PASS=1 -A File_Gamma=1.0 Bits_Per_Color=16"
else DIR=frames_color; PRE=c; OPTS=""; fi
mkdir -p $DIR
S=""
for ((f=FIRST; f<=LAST; f++)); do
  out=$(printf "%s/%s%04d.png" $DIR $PRE $f)
  inc=$(printf "anim/f%04d.inc" $f)
  if [ ! -s "$out" ] || [ "$out" -ot film.pov ] || [ "$out" -ot "$inc" ]; then S=$f; break; fi
done
if [ -z "$S" ]; then echo "$PASS $FIRST-$LAST already up to date"; exit 0; fi
echo "$PASS pass frames $S-$LAST  start $(date +%T)"
povray film.ini $OPTS +SF$S +EF$LAST +O$DIR/$PRE +L$INC -V > log_${PASS}_${FIRST}.txt 2>&1 || { echo "$PASS pass FAILED"; tail -20 log_${PASS}_${FIRST}.txt; exit 1; }
echo "$PASS pass done $(date +%T)"
