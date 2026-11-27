#!/bin/bash
# Run Blender through the safety wrapper (below-normal priority, 6 of 12 logical cores, RAM guard, one heavy job at a time).
# usage:  [STYLE=clay SCENE_MODULES=... THROTTLE=0.5] bash blender_spike/bl.sh <log file> <scene.py arguments, e.g. --frames 310 --res 480x270 --outdir X>
# stdout of Blender goes to <log file>, stderr to <log file>.err. Exit code: 0 ok, 2 refused (busy / low RAM), 3 stopped by the RAM watchdog.
LOG=$1; shift
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "D:/source/pov-ray/blender_spike/safe_run.ps1" \
  -Exe "D:/source/pov-ray/blender_spike/blender/blender.exe" \
  -Arguments "-b --factory-startup -noaudio --python-exit-code 1 -t 6 -P D:/source/pov-ray/blender_spike/scene.py -- $*" \
  -Log "$LOG" -Cores 6
