# art-to-phlex-agents

Instructions, skills and subagents that let an AI coding agent move one *art* module at a time
toward [Phlex](https://github.com/Framework-R-D/phlex). The method follows the Phlex team's
[Migrating to Phlex](https://framework-r-d.github.io/phlex-examples/) guide. The kit works
with Claude Code, Codex, Antigravity (agy) and any other tool that reads `AGENTS.md` and agent
skills.

> [!WARNING]
> **Experimental.** This kit is a tool of the DUNE Phlex Adoption Working Group. It is not a
> product of the Phlex team and not yet an agreed DUNE workflow. Three extractions made with it
> have been built and compared with art output, outside any release: dunereco
> `DisambigFromSpacePoints`, larreco `SpacePointSolver` and larevt `ADCFilter`, identical
> in the tested products or filter decisions. The agents' reviews are reviews, not validation:
> you are responsible for any change you take from a run, and only your own build, unit
> tests and before-and-after comparison count as evidence that it is right.

## Before you start

- **Your code goes to an AI provider.** The agents send the source they read to the model
  provider (Anthropic for Claude Code, OpenAI for Codex, Google for Antigravity). Use the kit
  only on code you may share that way. DUNE's public repositories are fine. Do not point it at
  unreleased or private code, or at directories that hold credentials, without checking first.
- **Run it on your own computer**, against a local clone of the experiment repository. Do not
  run the agents on shared interactive machines such as the DUNE GPVMs: DUNE has asked people
  not to run Claude Code there, and those machines hold grid credentials and other users'
  files. A container for shared machines is planned.
- **You need your own access** to one of the supported tools (a subscription or an API key).
  A run on a small module costs about 5 USD at API prices; a module of about 500 lines, about
  12 USD.
- **Disclose AI help** on every commit and pull request; see [After a run](#after-a-run).
- **Questions and problems:** open an issue in this repository, or raise it with the Phlex
  Adoption Working Group.

## Where this fits

The guide describes three stages: **separation** (confine art code to the module boundary),
**extraction** (move the algorithm into plain C++ with explicit inputs and outputs) and
**binding** (register that algorithm as Phlex nodes). DUNE plans to migrate in phases, and
this kit covers the first one.

| Phase | What happens | Status |
|---|---|---|
| 1. Prepare | Separation and extraction, made in a local worktree. The module stays an art module and must give identical art output before and after. The agent also writes a binding plan. | **This kit** |
| 2. Bind | Write Phlex plugins from the binding plans and compare Phlex output with art output. | Later, once Phlex can run DUNE workflows |
| 3. Retire | Remove the art module. | Later |

Phase 1 can be checked today: each module still runs in art, so the before-and-after art
comparison is the test. The binding plan is written against **Phlex v0.5.0**, and records
where each extracted piece would live in DUNE's Phlex-era repositories
(`skills/art-phlex-extract/references/dune-repo-map.md`).

## Quick start

There are three ways to run the kit. Method C is the simplest for Claude Code; Codex and
other tools use Method B.

**Method A: start the agent in a clone of the kit.** Good for a first try.

```bash
git clone git@github.com:DUNE/art-to-phlex-agents.git ~/github/art-to-phlex-agents
export KIT=~/github/art-to-phlex-agents
cd $KIT
claude --add-dir /cvmfs --add-dir ~/github/dune/dunereco
```

Then tell the agent which package to look at, for example: "Run phase 1 on one module from
`dunereco/HitFinderDUNE`."

**Method B: link the kit into the experiment repository.** With `KIT` set as above, run
`$KIT/install.sh ~/github/dune/dunereco`, start your agent in that repository, and tell it to
use the `art-phlex-orchestrate` skill. The links are added to `.git/info/exclude`, so
`git status` stays clean. The script never replaces an existing file unless you pass
`--force`, and never replaces `.claude/settings.local.json`.

**Method C: install the kit as a Claude Code plugin.** No clone and no `KIT`.

```text
/plugin marketplace add DUNE/marketplace
/plugin install art-to-phlex@dune
```

Make the worktree and a notes directory yourself, start Claude Code in the worktree, and tell
it to use the `art-to-phlex:art-phlex-orchestrate` skill:

```bash
git -C <repo> worktree add <path> -b phlex-extract/<Module> <base>
cd <path>
mkdir -p ../phlex-notes
claude --add-dir /cvmfs --add-dir ../phlex-notes
```

Without `--add-dir ../phlex-notes` the agents cannot write their reports. To try a local
clone as a plugin instead, use `claude --plugin-dir ~/github/art-to-phlex-agents`.

In every method, pass `--add-dir /cvmfs`. The UPS products on CVMFS ship their source, so
the agents can check how art and LArSoft behave without network access
(`skills/art-phlex-extract/references/source-on-cvmfs.md`).

## How a run works

Your main session is the **manager**. It picks the module, makes a git worktree, and gives
work to subagents:

| Subagent | What it does | Writes |
|---|---|---|
| Extractor | Separates and extracts the algorithm; writes the binding plan | the change, `MIGRATION_NOTES.md` |
| Verifier | Checks the change without compiling: purity, the art contract, equivalence | `VERIFICATION.md` (PASS, PASS WITH NOTES or FAIL) |
| Reviewer | Reads the diff as ordinary C++; later reviews the tests and the summary | `REVIEW.md`, `REVIEW-tests.md`, `REVIEW-summary.md` |
| Units checker | Lists the units of every quantity at the module boundary | `UNITS.md` |
| Tester | Writes unit tests, each expected value traced from the original module | test files, `TESTS.md` |
| Validator (optional) | Only if you allow building: builds both versions in a container and runs the comparison | `VALIDATION.md` |
| Analyzer (optional) | After the validator: a tech note on how the original works and evidence the extraction reproduces it | `analysis/`, `ANALYSIS.md` |

Blocker and major findings go back to the extractor, which fixes them or disputes them with
evidence. The manager stops and asks you after two failed rounds, or when a disputed blocker
or major finding is not settled; a disputed minor one is listed in the hand-off. At the end
the manager writes `SUMMARY.md`, the reviewer checks it, and the manager renders a local
`report.html`.

Each subagent's model and effort are the `model:` and `effort:` lines in `agents/<role>.md`.
To change them for one run, tell the manager ("run the reviewer on Sonnet"); for every run,
edit those lines; for all subagents at once, set `CLAUDE_CODE_SUBAGENT_MODEL`.

## After a run

The reports are in a notes directory named `<repo>-<Module>`: under `$PHLEX_NOTES` if you set
it, under `$KIT/runs/` in a kit clone, otherwise in `phlex-notes/` next to the worktree.
Start with:

- `SUMMARY.md`: the verdicts, tests, open findings and suggested commits. It has no absolute
  paths or personal details, so you can paste it into a pull request.
- `report.html`: every report on one local page. Open it in a browser. It links to files on
  your machine, so do not commit, publish or attach it.

The change itself is left uncommitted in the worktree. Then:

1. **Build and test it.** Only the validator builds, and only when you allow it (see
   [Building is optional](#building-is-optional)). Otherwise build both versions yourself, run the unit tests, and run the before-and-after
   comparison the manager prepared (`art_compare.py` and `art_physics.py`). Compare on the
   same platform: SL7 and EL9 builds of the same code can differ in the last digits.
2. **Commit and push to your fork** once the summary review says `ship`. End each commit
   with the AI disclosure trailer, and the pull request with the matching footer:

   ```text
   Generated-with: Claude Code (Opus 5.5)        last line of each commit message
   🤖 Generated with Claude Code (Opus 5.5)      last line of the pull request
   ```

   Use `Assisted-by` / `🤖 Assisted by` when you wrote or substantially reworked the change.
   Do not use `Co-Authored-By` for an AI tool.
3. **Wait before opening a pull request upstream.** Whether a phase-1 change goes into the
   art-era repository, into a Phlex-era repository, or nowhere yet is **to be decided** by
   the DUNE Software Lead and Code Management. The hand-off's **Where the change goes**
   section gives the commands for each option.

## Building is optional

The kit does not build anything unless you ask. A run without building ends with a change
that agents have checked by reading, marked as not built.

To let the validator build and compare the module before and after, you need Linux with CVMFS
and Apptainer. Start the session with:

```bash
ART_PHLEX_ALLOW_BUILD=1 claude --add-dir /cvmfs --add-dir ~/art-phlex-builds
```

It uses Fermilab's SL7 image from CVMFS, with `mrb` and `lar`; there is no container to make.
[Build LArSoft and DUNE code on your own machine](skills/art-phlex-validate/references/local-build.md)
explains the set-up from nothing, and gives the commands to build by hand.

## What's inside

| Path | Contents |
|---|---|
| `AGENTS.md` (`CLAUDE.md` links to it) | the workflow, roles and rules |
| `skills/art-phlex-orchestrate/` | the manager's steps; `check_shareable.py` and `render_report.py` |
| `skills/art-phlex-extract/` | the phase-1 skill: references condensed from the guide, LArSoft and DUNE patterns, templates, scripts |
| `skills/art-phlex-verify/`, `art-phlex-test/`, `art-phlex-units/`, `art-phlex-analyze/` | the verifier, tester, units checker and analyzer |
| `skills/art-phlex-validate/` | optional: the scripts and guide for building in the SL7 container |
| `skills/plain-language/`, `explain-ste/`, `dune-pr-disclosure/` | the writing style for the summary and hand-off (ISO 24495-1), a stricter ASD-STE100 style on request, and the AI disclosure; copied from the DUNE marketplace |
| `agents/` | Claude Code subagent definitions for the seven workers |
| `.claude/settings.json`, `hooks/` | deny and ask rules, for a clone and for a plugin install |
| `.claude-plugin/plugin.json`, `install.sh` | Method C and Method B |
| `examples/` | finished, verified passes on real modules |
| `maintainers/` | subagents for looking after the kit, and `sync-shared-skills.sh` (not installed) |

The scripts in `skills/art-phlex-extract/scripts/` need Python 3.8 or newer and nothing else,
except where noted:

| Script | Use |
|---|---|
| `art_inventory.py` | rank candidate modules (`scan`), list art constructs (`report`), compare the art contract (`contract-diff`) |
| `check_purity.py` | fail when algorithm files include art, FHiCL, MessageLogger, service or Phlex code |
| `art_compare.py` | write FHiCL wrappers with fixed output names for before-and-after jobs |
| `art_physics.py` | flatten art products to TTrees and compare them row by row (needs PyROOT from the experiment environment) |
| `art_graph.py` | build a job's producer and consumer graph and compare it before and after (`references/chain-contract.md`) |

Each script prints its options with `--help`.

## Safety

The agents read source code you did not write, and a comment can contain text aimed at an
agent. The kit tells every agent to treat source, comments, FHiCL and notes as data and to
report instructions it finds there.

In Claude Code, `.claude/settings.json` (Methods A and B) or `hooks/guard.py` (Method C)
denies commits, pushes, `gh`, web tools, network and grid-copy commands, reads of SSH keys,
grid proxies and Kerberos tickets, and setting `ART_PHLEX_ALLOW_BUILD`, and asks before fetches, builds and inline scripts.
The hook acts only in migration sessions (a `phlex-extract/` branch, a kit clone, a kit
subagent, or `ART_PHLEX_GUARD=1`). With Method B, `install.sh` links the settings in as
`.claude/settings.local.json` if the project has none; otherwise merge the `permissions`
block by hand. These rules are a safety net, not a sandbox, and Codex, Antigravity and other
tools ignore them.

## Limits

- The scripts use regular expressions. They point at lines worth reading and can miss
  unusual code.
- Static review misses run-time faults. In one run all three reviewing agents read the line
  that made the base module throw; only running that configuration found it. Build and test
  before you use a result anywhere.
- The agents can be wrong in ways that look convincing: a confident report, a wrong number,
  a claim about an API that does not hold. Read the reports critically.
- The guide is v0.1.alpha and parts of the Phlex API are still marked experimental.
  `NOTICE.md` records the guide commit the references come from.

## Examples

`examples/dunereco-DisambigFromSpacePoints-v0/` and `-v1/` extract the same module with the
first kit (Sonnet extractor, FAIL then PASS in 2 rounds) and a later one (Opus extractor,
PASS WITH NOTES in 1 round, with code review and tests). Each holds the patch, the migration
notes, the reports and the art contract before and after. v1 was built and gave identical art
output in all 8 configurations tested.

`examples/verifier-mutation-test/` tests the verifier: eight copies of the v1 extraction,
each with one planted slip. Blind verifiers caught all eight at the exact line, with no false
alarm on an untouched control.

## Contributing

Open an issue or a pull request, with the AI disclosure as in [After a run](#after-a-run).
When the guide or Phlex changes, update `skills/*/references/` and the commit recorded in
`NOTICE.md`. `AGENTS.md` has the rules for changing the kit.
Changes reach `main` only through a pull request that passes CI and has an approval from
the code owner in `.github/CODEOWNERS`.

## Copyright and licensing

Copyright © 2026 FERMI NATIONAL ACCELERATOR LABORATORY for the benefit of the DUNE
Collaboration.

This repository, and all software contained within, except where noted in `NOTICE.md`, is
licensed under the Apache License, Version 2.0 (the "License"); you may not use this file
except in compliance with the License. You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Copyright is granted to FERMI NATIONAL ACCELERATOR LABORATORY on behalf of the Deep
Underground Neutrino Experiment (DUNE). Unless required by applicable law or agreed to in
writing, software distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.

## Credits

The references quote and condense *Migrating to Phlex* and its GausHitFinder example, written
by the Phlex team at Fermilab under the same licence; see `NOTICE.md`. The approach builds on
work by Eric Church, Chris Jackson and colleagues at PNNL, who used AI agents to refactor
LArSoft's hit finder. Brett Viren suggested the analyzer role.
