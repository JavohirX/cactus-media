"""PreToolUse guard for the Agent tool: crew agents must be spawned from the repo root.

Why: an agent with `memory: project` keeps its memory in <session working dir>/.claude/agent-memory/<name>/.
When the main session had cd'ed into a sub-folder (trip_trap/, production/...), each spawn read and wrote a
different memory folder, so lessons were scattered over 11 folders and the Director ran with none of its
memory (found 2026-12-17). This hook blocks a crew spawn unless the session's working dir is the repo root.
Fails open on malformed input: it protects memory, not the PC.
"""
import json
import os
import sys

CREW = {
    "director", "storyboard", "art-director", "landscape-designer", "animator", "editor", "sound",
    "qa-checker", "cold-viewer", "rigger", "scout", "pipeline-td", "puppet-maker",
}


def norm(p):
    return os.path.normcase(os.path.normpath(os.path.abspath(p))).rstrip("\\/")


def main():
    try:
        data = json.load(sys.stdin)
        agent = (data.get("tool_input") or {}).get("subagent_type") or ""
        cwd = data.get("cwd") or ""
    except Exception:
        return 0
    if agent not in CREW or not cwd:
        return 0
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if norm(cwd) == norm(root):
        return 0
    sys.stderr.write(
        f"spawn_root_guard: crew agent '{agent}' must be spawned from the repo root, but the session is in {cwd}. "
        f"Its project memory would go to {os.path.join(cwd, '.claude', 'agent-memory', agent)} instead of the shared one. "
        f"Run `cd \"{root}\"` in Bash first, then spawn again.\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
