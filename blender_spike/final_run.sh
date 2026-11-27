#!/bin/bash
# Full shot C pipeline: render all 120 frames (one Blender process), compare with the POV references, error map, encode clip + sheet.
# Run from d:/source/pov-ray in Git Bash. Needs ref_pov_720/p0265..p0384.png (blender_spike/after_render.sh makes them).
cd /d/source/pov-ray || exit 1
rm -rf blender_spike/out_shotC
./blender_spike/blender/blender.exe -b --factory-startup -noaudio --python-exit-code 1 -P blender_spike/scene.py -- --frames 265-384 --res 1280x720 --outdir blender_spike/out_shotC > blender_spike/shotC_log.txt 2>&1
echo "render exit=$?"
grep "RENDER_SECONDS" blender_spike/shotC_log.txt | awk '{s+=$4; u+=$6; if(NR>1){w+=$4; n++}} END {printf "frames %d | total %.1f s | cold first %.1f s | warm avg %.3f s | python update avg %.3f s\n", NR, s, s-w, w/n, u/NR}'
python -I blender_spike/compare_all.py 265 384 2>&1 | grep -E "frames compared|colour MAE|pixels differing|edge MAE|mean jitter"
python -I blender_spike/error_map.py 8 265 384 | sed -n 1,11p
python blender_spike/make_clip.py blender_spike/out_shotC 265 384 blender_spike/shotC_blender_720p.mp4 6
