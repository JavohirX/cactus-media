"""PreToolUse guard for the cold-viewer agent: it may only see the package the Producer prepared.

The Cold Viewer judges a film the way a first-time viewer does, so it must not read the bible, the notes, the code or
file names that give the intent away. It may Read only:
  - files inside a production/cold/ folder (the neutral package: numbered sheets + brief.txt), and
  - its own skill folder .claude/skills/film-cold-viewer/
It may Write/Edit only inside a production/cold/ folder. Every other tool (Glob, Grep, Bash, web) is blocked.
Exit 2 blocks the call; Claude Code shows stderr to the agent.
"""
import json
import os
import re
import sys

ALLOWED_READ = (r"/production/cold/", r"/\.claude/skills/film-cold-viewer/")
MSG = ("Blocked for the cold viewer: {}. You only see the package in production/cold/<tag>/ "
       "(the files named in your spawn prompt). Judge what is on screen; do not look for the intent.")


def norm(p):
    p = str(p or "").replace("\\", "/")
    p = os.path.normpath(p).replace("\\", "/")
    return "/" + p.lower().lstrip("/")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        print(MSG.format("unreadable hook input"), file=sys.stderr)
        return 2
    tool = str(data.get("tool_name", ""))
    ti = data.get("tool_input") or {}
    path = norm(ti.get("file_path") or ti.get("notebook_path") or "")
    if ".." in path.split("/"):
        print(MSG.format("relative path with '..'"), file=sys.stderr)
        return 2
    if tool == "Read":
        if any(re.search(p, path) for p in ALLOWED_READ):
            return 0
        print(MSG.format("reading %s" % (ti.get("file_path") or "?")), file=sys.stderr)
        return 2
    if tool in ("Write", "Edit", "MultiEdit"):
        if re.search(ALLOWED_READ[0], path):
            return 0
        print(MSG.format("writing outside production/cold/"), file=sys.stderr)
        return 2
    print(MSG.format("the %s tool" % tool), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
