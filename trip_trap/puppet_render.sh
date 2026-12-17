#!/bin/bash
# The puppet maker's ONLY render door (allowed by .claude/hooks/puppet_guard.py; every other script stays blocked for it).
# Pre-flight (puppet_preflight.ps1), then ONE guarded Blender job (tt_blender.sh -> safe_run.ps1: RAM watchdog, BelowNormal,
# 4 cores), then a check for GPU driver resets during the job.
#   bash trip_trap/puppet_render.sh turn <module> <outdir> [look_puppet.py options...]   turnaround on the paper sweep
#   bash trip_trap/puppet_render.sh stills <request.md> <outroot>                          in-set stills (Trip-Trap request lines)
# Exit: 0 ok, 2 refused by pre-flight, 3 stopped by the RAM watchdog, 4 a driver reset happened (back off: fewer views, lower
# spp, --fur-shadow 0, close-ups last), other = Blender failed (read the log).
cd "$(dirname "$0")" || exit 1
unset MINFREE KILLGB CORES TT_HOT TT_RESUME TT_PACE          # the guard thresholds are never set from here
MODE="${1:-}"; shift || true
case "$MODE" in turn|stills) ;; *) echo "usage: puppet_render.sh turn <module> <outdir> [opts] | stills <request.md> <outroot>"; exit 1 ;; esac
MINGB=4; [ "$MODE" = "stills" ] && MINGB=6
pre=$(powershell.exe -NoProfile -ExecutionPolicy Bypass -File "D:/source/pov-ray/trip_trap/puppet_preflight.ps1" -MinGB $MINGB)
rc=$?
echo "$pre"
[ $rc -eq 0 ] || exit 2
since=$(date "+%Y-%m-%d %H:%M:%S")
case "$MODE" in
  turn)
    MOD="$1"; OUT="$2"; shift 2
    [[ "$MOD" =~ ^[A-Za-z0-9_]+$ ]] || { echo "bad module name: $MOD"; exit 1; }
    mkdir -p "$OUT"
    LOG="$OUT/render_$(date +%H%M%S).log"
    bash tt_blender.sh "$LOG" "D:/source/pov-ray/trip_trap/src/look_puppet.py" --module "$MOD" --out "$OUT" "$@" 2>&1 | tail -1
    rc=${PIPESTATUS[0]}
    grep -E "^  [a-z_]+: box|lowest z|^view |DONE|Error|Traceback" "$LOG" | head -40
    echo "log: $LOG"
    ;;
  stills)
    REQ="$1"; ROOT="$2"
    if grep -v '^#' "$REQ" | grep -qE 'MINFREE|KILLGB|CORES|TT_HOT|TT_RESUME|TT_PACE'; then
      echo "REFUSED: the request sets a guard threshold (MINFREE/KILLGB/CORES/TT_HOT/TT_RESUME/TT_PACE)"; exit 2
    fi
    QUEUE_MIN=10 bash run_requests18.sh "$REQ" "$ROOT"
    rc=$?
    ;;
  *) echo "usage: puppet_render.sh turn <module> <outdir> [opts] | stills <request.md> <outroot>"; exit 1 ;;
esac
n=$(powershell.exe -NoProfile -Command "@(Get-WinEvent -FilterHashtable @{LogName='System'; Id=153; StartTime=[datetime]'$since'} -ErrorAction SilentlyContinue).Count")
n=$(echo "$n" | tr -dc '0-9')
if [ "${n:-0}" -gt 0 ]; then
  echo "GPU DRIVER RESET during this job ($n). Back off before the next one: fewer views per call, close-ups last, --samples 16, --fur-shadow 0."
  exit 4
fi
exit $rc
