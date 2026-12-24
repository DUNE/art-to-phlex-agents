#!/usr/bin/env python3
"""PreToolUse guard for art-to-Phlex sessions, used when the kit is installed as a plugin.

A plugin cannot set permission rules, and a plugin hook runs in every session where the
plugin is enabled. So this hook first decides whether the session is a migration session,
and does nothing otherwise. It is active when any of these holds:

  - ART_PHLEX_GUARD=1 in the environment;
  - the tool call comes from one of the kit's subagents (agent type containing "phlex-");
  - the session's directory is on a git branch named phlex-extract/...;
  - the session's directory is inside a checkout of the kit.

Before that, in every session, it allows Read, Grep and Glob on the plugin's own files
(under CLAUDE_PLUGIN_ROOT). The skills and agents read the kit's instructions and
references with those tools, and Claude Code treats the plugin directory as outside the
session's working directories, so without this a headless run is denied them.

When active, it applies the same rules as the kit's .claude/settings.json: it denies
commits, pushes, hard resets, gh, network and remote-copy tools, web tools and credential
reads, and asks before fetches, builds, jobs, container shells and inline scripts. It also
denies setting ART_PHLEX_ALLOW_BUILD, which only the human may do.

These are pattern matches on simply split commands, not a sandbox. Standard library only,
Python 3.8 or later.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

sys.dont_write_bytecode = True

DENY_COMMANDS = {
    "gh", "curl", "wget", "nc", "ncat", "ssh", "scp", "sftp", "rsync", "xrdcp", "ifdh",
    "gfal-copy",
}
ASK_COMMANDS = {
    "make", "cmake", "ctest", "ninja", "mrb", "spack", "g++", "gcc", "c++", "cc", "clang++",
    "clang", "art", "lar",
}
DENY_GIT = {"commit", "push", "send-email"}
ASK_GIT = {"fetch", "pull", "clone", "remote"}
INLINE_SCRIPT = {"python": "-c", "python3": "-c", "bash": "-c", "sh": "-c"}
CREDENTIALS = re.compile(
    r"(^|/)\.ssh(/|$)|(^|/)\.globus(/|$)|(^|/)\.netrc$|(^|/)x509up_[^/]*$|(^|/)krb5cc_[^/]*$"
)
WRAPPERS = {"sudo", "env", "command", "nice", "nohup", "time", "exec", "xargs"}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
# Only the person who starts the session may allow building (art-phlex-validate).
ALLOW_BUILD = re.compile(r"\bART_PHLEX_ALLOW_BUILD=")
CONTAINER_SHELL = "sl7_shell.sh"
KIT_HEADER = "# AGENTS.md: art-to-Phlex migration kit"


def decide(decision: str, reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": f"art-to-phlex kit rule: {reason}."
        + ("" if decision == "allow" else " Ask the human."),
    }}))
    sys.exit(0)


def inside_kit(path: str) -> bool:
    path = os.path.abspath(path)
    while True:
        agents = os.path.join(path, "AGENTS.md")
        if os.path.isfile(agents):
            try:
                with open(agents, encoding="utf-8") as f:
                    if f.readline().startswith(KIT_HEADER):
                        return True
            except OSError:
                pass
        parent = os.path.dirname(path)
        if parent == path:
            return False
        path = parent


def on_extract_branch(cwd: str) -> bool:
    try:
        out = subprocess.run(["git", "-C", cwd, "branch", "--show-current"],
                             capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return False
    return out.stdout.strip().startswith("phlex-extract/")


def active(event: dict) -> bool:
    if os.environ.get("ART_PHLEX_GUARD") == "1":
        return True
    if "phlex-" in str(event.get("agent_type") or ""):
        return True
    cwd = event.get("cwd") or os.getcwd()
    return on_extract_branch(cwd) or inside_kit(cwd)



def segments(command: str) -> list:
    """Split a command into simple commands at shell operators, keeping quoted text whole.

    shlex in punctuation mode returns |, ||, &&, ; and & as their own tokens and leaves
    quoted strings intact, so a grep pattern such as "a\\|art" is not read as a pipe into
    `art`. The contents of $( ) and backticks are scanned as well.
    """
    lex = shlex.shlex(command.replace("$(", " ; ").replace("`", " ; "), posix=True,
                      punctuation_chars=";&|()")
    lex.whitespace_split = True
    lex.commenters = "#"
    out, cur = [], []
    try:
        for tok in lex:
            if tok and set(tok) <= set(";&|()\n"):
                out.append(cur)
                cur = []
            else:
                cur.append(tok)
    except ValueError:  # unbalanced quotes: fall back to plain splitting
        return [command.split()]
    out.append(cur)
    return [c for c in out if c]


def strip_prefix(argv: list) -> list:
    i = 0
    while i < len(argv):
        w = argv[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w):
            i += 1
        elif os.path.basename(w) in WRAPPERS:
            i += 1
            while i < len(argv) and argv[i].startswith("-"):
                i += 1
        else:
            break
    return argv[i:]


def git_subcommand(args: list) -> list:
    """The git subcommand and what follows it, skipping global options."""
    i = 0
    while i < len(args):
        if args[i] in GIT_OPTS_WITH_VALUE:
            i += 2
        elif args[i].startswith("-"):
            i += 1
        else:
            return args[i:]
    return []


def check_bash(command: str) -> None:
    if ALLOW_BUILD.search(command):
        decide("deny", "agents never set ART_PHLEX_ALLOW_BUILD; the human allows building")
    for argv in segments(command.replace("\n", " ; ")):
        argv = strip_prefix(argv)
        if not argv:
            continue
        for w in argv:
            if CREDENTIALS.search(os.path.expanduser(w)):
                decide("deny", f"no reading credential files ({w})")
        cmd = os.path.basename(argv[0])
        if cmd == "git":
            rest = git_subcommand(argv[1:])
            sub = rest[0] if rest else ""
            if sub in DENY_GIT:
                decide("deny", f"agents never run git {sub}")
            if sub == "reset" and "--hard" in rest:
                decide("deny", "agents never run git reset --hard")
            if sub in ASK_GIT:
                decide("ask", f"git {sub} reaches the network")
            continue
        if cmd in DENY_COMMANDS:
            decide("deny", f"{cmd} is a network or publishing tool")
        if cmd in ASK_COMMANDS:
            decide("ask", f"{cmd} builds or runs jobs; the human sets the build policy")
        if CONTAINER_SHELL in (os.path.basename(w) for w in argv[:2]):
            decide("ask", "a container shell can build or run anything")
        if INLINE_SCRIPT.get(cmd) in argv[1:2]:
            decide("ask", f"inline {cmd} scripts need the human's approval")


def own_file(path: str) -> bool:
    """True if path is inside this plugin's install directory."""
    root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if not root or not path:
        return False
    root = os.path.realpath(root)
    path = os.path.realpath(os.path.expanduser(path))
    try:
        return os.path.commonpath([root, path]) == root
    except ValueError:
        return False


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)
    tool = event.get("tool_name", "")
    if tool not in {"Bash", "Read", "Edit", "Write", "Grep", "Glob", "WebFetch", "WebSearch"}:
        sys.exit(0)
    tool_input = event.get("tool_input") or {}
    if tool in {"Read", "Grep", "Glob"}:
        if own_file(tool_input.get("file_path") or tool_input.get("path") or ""):
            decide("allow", "reading the kit's own files")
    if not active(event):
        sys.exit(0)
    if tool in {"WebFetch", "WebSearch"}:
        decide("deny", "no web access in a migration session")
    if tool == "Bash":
        check_bash(tool_input.get("command", ""))
    else:
        path = tool_input.get("file_path") or tool_input.get("path") or ""
        if CREDENTIALS.search(os.path.expanduser(path)):
            decide("deny", f"no reading credential files ({path})")
    sys.exit(0)


if __name__ == "__main__":
    main()
