#!/bin/bash
# Guarded Blender run for Trip-Trap:  bash tt_blender.sh <log> <script.py> [script args...]
# below-normal priority, last 4 of 12 cores, thermal governor inside the script (src/thermal.py), one heavy job at a time, RAM watchdog (safe_run.ps1).
LOG=$1; SCRIPT=$2; shift 2
MSYS_NO_PATHCONV=1 powershell.exe -NoProfile -ExecutionPolicy Bypass -File "D:/source/pov-ray/trip_trap/safe_run.ps1" \
  -Exe "D:/source/pov-ray/blender_spike/blender/blender.exe" \
  -Arguments "-b --factory-startup -noaudio --python-exit-code 1 -t 4 -P $SCRIPT -- $*" \
  -Log "$LOG" -Cores ${CORES:-4} -MinFreeStartGB ${MINFREE:-2.0} -MinFreeKillGB ${KILLGB:-0.9}
