#!/bin/bash
# Spike step 1 (the gate): does headless Blender render on this machine, which GPU does it use, how fast is it?
# usage (Git Bash):  bash blender_spike/gate.sh      -> blender_spike/api_dump.txt and blender_spike/gate_results.txt
cd "$(dirname "$0")" || exit 1
B=./blender/blender.exe
FLAGS="-b --factory-startup -noaudio --python-exit-code 1"
LOG=gate_results.txt
: > $LOG

run() {  # run <label> <args...>; wall-clock of the whole process is logged too (startup + shader compile included)
  label=$1; shift
  s=$(date +%s%N)
  "$B" $FLAGS "$@" >> $LOG.part 2>&1
  rc=$?
  e=$(date +%s%N)
  echo "[$label] exit=$rc wall=$(( (e - s) / 10000000 ))e-2 s" | tee -a $LOG
  grep -E "RESULT|ENGINE|DEVICE|BLENDER |Error|error|Traceback|Exception" $LOG.part | tail -n 14 >> $LOG
  : > $LOG.part
}

echo "== api probe (version, factory state, GPU used, node sockets)" | tee -a $LOG
"$B" $FLAGS -P api_probe.py > api_dump.txt 2>&1; echo "probe exit=$?" | tee -a $LOG
grep -A3 -E "^## (VERSION|GPU)" api_dump.txt | tee -a $LOG

echo "== EEVEE" | tee -a $LOG
run eevee-480x270   -P hw_test.py -- eevee  480  270 3 out/hw_eevee_480.png
run eevee-1280x720  -P hw_test.py -- eevee 1280  720 3 out/hw_eevee_720.png
run eevee-1920x1080 -P hw_test.py -- eevee 1920 1080 3 out/hw_eevee_1080.png

echo "== Cycles (CUDA)" | tee -a $LOG
run cycles-480x270  -P hw_test.py -- cycles  480  270 2 out/hw_cycles_480.png
run cycles-1280x720 -P hw_test.py -- cycles 1280  720 2 out/hw_cycles_720.png
rm -f $LOG.part
echo "done -> $LOG, api_dump.txt, out/hw_*.png"
