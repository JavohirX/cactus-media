#!/bin/bash
# Render the claymation film: 720 poses (frames 1,3,5..1439), each held for 2 frames at 24 fps (stop-motion on twos).
# Resumable: frames already on disk are skipped (SKIP_EXISTING). Run from d:/source/pov-ray in Git Bash:
#   bash blender_spike/render_clay.sh [first] [last]        (default 1 1439; use a sub-range for tests)
cd /d/source/pov-ray || exit 1
FIRST=${1:-1}
LAST=${2:-1439}
MODS=${SCENE_MODULES:-mod_props,mod_plant,mod_sol,mod_fx}
OUT=${CLAY_OUT:-blender_spike/out_clay}
mkdir -p "$OUT"
echo "render $FIRST-$LAST:2 modules=$MODS out=$OUT $(date +%H:%M:%S)"
STYLE=clay HOLD=2 SKIP_EXISTING=1 SCENE_MODULES=$MODS ./blender_spike/blender/blender.exe -b --factory-startup -noaudio --python-exit-code 1 \
  -P blender_spike/scene.py -- --frames $FIRST-$LAST:2 --res ${CLAY_RES:-1280x720} --outdir "$OUT" > "$OUT/render_log.txt" 2>&1
echo "render exit=$? $(date +%H:%M:%S); poses on disk: $(ls $OUT/b*.png 2>/dev/null | wc -l)"
grep "RENDER_SECONDS" "$OUT/render_log.txt" | awk '{s+=$4; n++} END {if (n) printf "%d frames this run, avg %.2f s/frame\n", n, s/n}'
