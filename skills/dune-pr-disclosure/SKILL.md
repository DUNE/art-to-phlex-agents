---
name: dune-pr-disclosure
description: Add AI disclosure to DUNE commits and pull requests - a Generated-with or Assisted-by trailer on every AI-assisted commit and one matching 🤖 footer line in the PR description, naming the tool and model. Use when writing a commit message or PR description for AI-assisted work, or when asked how to disclose AI assistance.
---

# AI disclosure on DUNE commits and pull requests

## Pull request

End the pull request description with one line:

- `🤖 Generated with <tool> (<model>)` when the model wrote the change and the person reviewed
  it. A phase-1 art-to-Phlex pass made by the kit's extractor agent is this case.
- `🤖 Assisted by <tool> (<model>)` when the person wrote or substantially reworked the
  change with AI help.

Example: `🤖 Generated with Claude Code (Opus 5.5)`.

Check the tool and model against the session information. If you do not know the model
version, ask; do not guess. If several models did the work, name the one that wrote the
change.

Ordinary editor completion needs no footer.

## Commits

Add a git trailer to every commit that AI wrote or helped with, on the last line of the
message after a blank line. Use the same choice as the pull request footer:

```text
Fix CMake test registration

Generated-with: Claude Code (Opus 5.5)
```

or `Assisted-by: <tool> (<model>)`. Use exactly these keys so that `git log
--grep='^Generated-with:'` and `git interpret-trailers` find them. No emoji in trailers.

Do not use `Co-Authored-By` for an AI tool; the tool is not an author. If the tool adds that
trailer automatically, turn it off (in Claude Code, set `attribution.commit` to `""` in
`.claude/settings.json`) and add the trailer above instead.

If the user's own instructions forbid AI trailers, say so and ask which rule applies in this
repository. Do not silently pick one.

With squash merging, keep the trailer in the squashed commit message.

*Follows the draft DUNE AI usage policy (DUNE collaboration meeting, Campinas, September
2026). Not yet adopted.*
