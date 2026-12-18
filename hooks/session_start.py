#!/usr/bin/env python3
"""SessionStart hook for the plugin install: export KIT for later shell commands.

Claude Code fills in ${CLAUDE_PLUGIN_ROOT} in skill and agent text but does not put it in
the Bash tool's environment. If KIT is not already set, this writes `export KIT=<plugin
root>` to CLAUDE_ENV_FILE, which Claude Code runs before each Bash command. A KIT the user
set (a git checkout) always wins. Standard library only.
"""

import os
import shlex
import sys

sys.dont_write_bytecode = True


def main() -> None:
    root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    env_file = os.environ.get("CLAUDE_ENV_FILE")
    if os.environ.get("KIT") or not root or not env_file:
        return
    if not os.path.isfile(os.path.join(root, "AGENTS.md")):
        return
    with open(env_file, "a", encoding="utf-8") as f:
        f.write(f"export KIT={shlex.quote(root)}\n")


if __name__ == "__main__":
    main()
