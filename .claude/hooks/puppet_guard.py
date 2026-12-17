"""PreToolUse guard for the puppet-maker agent: the crew guard, with ONE door open.

The puppet maker's method only works with a tight render loop (build, render a turnaround, look, fix), so it may render, but
only through `bash trip_trap/puppet_render.sh turn|stills ...`, which runs the pre-flight (one heavy job, no start after crash
events, stop after two driver resets) and the RAM/CPU guards. Everything crew_guard blocks stays blocked, and so does any
command that names a guard threshold or the crash override. Exit 2 blocks the call; Claude Code shows stderr to the agent.
Limit: a Python script that spawns Blender through subprocess is not caught; the skill forbids it.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew_guard  # noqa: E402

DOOR = re.compile(r"""\bbash\s+["']?(?<![\w.-])(?:[A-Za-z]:)?(?:[\w.-]*[/\\])*puppet_render\.sh(?![\w.])["']?""", re.I)
PROTECTED = re.compile(r"(puppet_render\.sh|puppet_preflight\.ps1|tt_blender\.sh|safe_run\.ps1|thermal\.py|run_requests18\.sh|"
                       r"demo_stills18\.sh|[/\\]\.claude[/\\](hooks|settings[^/\\]*|agents)\b)", re.I)
NEVER = re.compile(r"\b(MINFREE|KILLGB|CORES|TT_HOT|TT_RESUME|TT_PACE|PUPPET_CRASH_ACK)\b|puppet_preflight|crew_guard|puppet_guard|"
                   r"safe_run|tt_blender", re.I)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    ti = data.get("tool_input") or {}
    path = str(ti.get("file_path") or ti.get("notebook_path") or "")
    if path:                                    # Write / Edit / NotebookEdit: the door, the guards and the safety scripts are off limits
        if PROTECTED.search(path.replace("\\", "/")) or PROTECTED.search(path):
            print("Blocked for the puppet maker: that file is part of the render door or the safety guards; only the user changes it.",
                  file=sys.stderr)
            return 2
        return 0
    cmd = str(ti.get("command", ""))
    if NEVER.search(cmd):
        print("Blocked for the puppet maker: the command names a guard, a guard threshold or the crash override. Render only with "
              "`bash trip_trap/puppet_render.sh turn|stills ...`; guard settings are the user's.", file=sys.stderr)
        return 2
    rest = DOOR.sub(" ", cmd).lower()
    for pat, what in crew_guard.BLOCK:
        m = re.search(pat, rest)
        if m:
            print(f"Blocked for the puppet maker: {what} ({m.group(0)}). The only render door is "
                  "`bash trip_trap/puppet_render.sh turn <module> <outdir> [opts]` or `... stills <request.md> <outroot>`. "
                  "To read a script, use Read.", file=sys.stderr)
            return 2
    if re.search(r"\bffmpeg\b", rest) and not re.search(r"-f\s+null\b", rest):
        print("Blocked for the puppet maker: ffmpeg that writes output (measuring with -f null is allowed).", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
