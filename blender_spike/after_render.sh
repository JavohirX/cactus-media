#!/bin/bash
# Continuation job: wait for the Blender shot C render to finish, encode it, then render POV-Ray references for ALL 120 frames
# (two halves in parallel) so every frame can be compared numerically. Run from d:/source/pov-ray in Git Bash.
cd /d/source/pov-ray || exit 1
until grep -q "Blender quit" blender_spike/shotC_log.txt 2>/dev/null; do sleep 3; done
echo "blender render done: $(ls blender_spike/out_shotC/*.png | wc -l) frames"
python blender_spike/make_clip.py blender_spike/out_shotC 265 384 blender_spike/shotC_blender_720p.mp4 6
echo "== POV references (720p, AA), two halves in parallel"
export MSYS_NO_PATHCONV=1
OUT=/cygdrive/d/source/pov-ray/blender_spike/ref_pov_720
A=$(seq 265 324 | tr '\n' ' ')
B=$(seq 325 384 | tr '\n' ' ')
/c/cygwin64/bin/bash.exe -lc "OUT=$OUT bash /cygdrive/d/source/pov-ray/blender_spike/ref_pov.sh 1280 720 1 $A" > blender_spike/pov_a.log 2>&1 &
/c/cygwin64/bin/bash.exe -lc "OUT=$OUT bash /cygdrive/d/source/pov-ray/blender_spike/ref_pov.sh 1280 720 1 $B" > blender_spike/pov_b.log 2>&1 &
wait
echo "POV references done: $(ls blender_spike/ref_pov_720/p*.png | wc -l) png"
tail -n 2 blender_spike/pov_a.log blender_spike/pov_b.log
