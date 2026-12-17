"""PreToolUse guard for the film-crew role agents: they may measure, never render.

Crew agents never need to run a .sh/.ps1/.bat/.cmd script: every render, queue, encode and
overnight runner in this repo is one (about 60 of them), so any command naming one is blocked.
Also blocked: Blender/POV-Ray binaries, the Python encoders and ffmpeg unless it only measures
(-f null). Exit 2 blocks the call; Claude Code shows stderr to the agent. To read a script, use
the Read tool. Limit: a Python script that spawns Blender through subprocess is not caught; the
skills forbid it.
"""
import json
import re
import sys

BLOCK = [
    (r"\.(sh|ps1|bat|cmd)\b", "a shell/PowerShell/batch script"),
    (r"\bblender(\.exe)?\b", "Blender"),
    (r"\b(povray|pvengine)\w*", "POV-Ray"),
    (r"\bpost_(film|animatic)\.py\b", "an encoder"),
    (r"\b(start-process|invoke-item)\b", "a detached process"),
]

MSG = ("Blocked for crew agents: {} ({}). File heavy jobs in production/requests/pass_NN.md; "
       "the Producer runs them one at a time through the guarded runners. To read a script, use Read.")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    cmd = str((data.get("tool_input") or {}).get("command", "")).lower()
    for pat, what in BLOCK:
        m = re.search(pat, cmd)
        if m:
            print(MSG.format(what, m.group(0)), file=sys.stderr)
            return 2
    if re.search(r"\bffmpeg\b", cmd) and not re.search(r"-f\s+null\b", cmd):
        print(MSG.format("ffmpeg that writes output; measuring with -f null is allowed", "ffmpeg"), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
