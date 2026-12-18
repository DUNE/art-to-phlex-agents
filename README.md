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
- **Follow the collaboration's AI guidance** and disclose AI help on every commit and pull
  request, as described under [How a run works](#how-a-run-works).
- **You need your own access** to one of the supported tools (a subscription or an API key).
  A run on a small module costs a few dollars; see [Models and cost](#models-and-cost).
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

DUNE's Phlex-era code goes into new repositories under `DUNE/`, split by subsystem:
`dunecore` becomes `dune-core` (with `dune-geo-utils` and `dune-utils`), `dunereco` becomes
`dune-fd-reco` and the protoDUNE repositories, and so on. The kit makes and checks each
extraction in a local worktree of the current repository, because only art can run the
before-and-after comparison today. Where the result then lands is **to be decided** by the DUNE
Software Lead and Code Management; see [Where the change goes](#where-the-change-goes). The binding plan
records where each extracted piece would live and which `dunecore` dependencies must move
first.
`skills/art-phlex-extract/references/dune-repo-map.md` has the mapping guide.

Phase 1 is worth doing now because it can be checked today. Each module still runs in art, so
the before-and-after art comparison is the test. The binding plan is written against
**Phlex v0.4.1** (2026-09-30). The guide itself is still v0.1.alpha, so where the guide and
v0.4.1 disagree, `binding-crosswalk.md` follows the v0.4.1 code and says so.

## What's inside

| Path | Contents | Linked into your repository by `install.sh` |
|---|---|---|
| `AGENTS.md` (`CLAUDE.md` links to it) | the workflow, roles and rules | no |
| `skills/art-phlex-orchestrate/` | the manager's workflow, so it also works outside the kit | yes |
| `skills/art-phlex-extract/` | phase-1 skill: references condensed from the guide, LArSoft and DUNE patterns, templates, scripts | yes |
| `skills/art-phlex-verify/` | static review of an extraction, without compiling | yes |
| `skills/art-phlex-units/` | boundary quantities, evidence for their units, and phase-2 actions | yes |
| `skills/art-phlex-test/` | characterization unit tests for the extracted algorithm | yes |
| `skills/art-phlex-analyze/` | a tech note: how the original module works, and evidence that the extraction reproduces it | yes |
| `skills/explain-ste/` | writes hand-off notes in ASD-STE100 style for readers whose first language is not English | yes |
| `skills/dune-pr-disclosure/` | adds the AI disclosure: a `Generated-with` or `Assisted-by` trailer on each commit and one footer line in the pull request | yes |
| `agents/` | Claude Code subagents: `phlex-extractor`, `phlex-verifier`, `phlex-reviewer`, `phlex-tester`, `phlex-validator`, `phlex-analyzer`, `phlex-units` | yes |
| `maintainers/agents/` | subagents for looking after the kit itself: `docs-writer`, `release-notes`, `security-auditor` | no |
| `.claude/settings.json` | adds `/cvmfs` as a readable directory; denies commits, pushes, `gh`, network tools and reads of credential files; asks before fetches, builds and inline scripts | as `.claude/settings.local.json`, if you have none |
| `install.sh` | links the skills and agents into another repository | |
| `examples/` | finished, verified passes on real modules | |

The scripts need Python 3.8 or newer and nothing outside the standard library:

- `art_inventory.py scan --rev REV DIR` ranks `*_module.cc` files as first candidates.
- `art_inventory.py report FILE` lists art constructs with line numbers: product retrieval,
  `art::Ptr` and `Assns`, services, tools, FHiCL, logging, and member state written outside
  constructors.
- `art_inventory.py contract-diff --before git:REV:FILE --after FILE` compares what the
  framework sees: products, consumes, FHiCL names and defaults, callbacks.
- `check_purity.py FILES` fails when extracted algorithm files include art, FHiCL,
  MessageLogger, service or Phlex code.
- `art_compare.py wrap JOB.fcl --prefix before|after` writes a FHiCL wrapper with fixed output
  file names. `art_compare.py diff BEFORE AFTER` compares flat trees entry by entry; it needs
  `uproot`, `awkward` and `numpy` in a virtual environment outside the experiment repository,
  and it cannot read real art event files.
- `art_physics.py flatten` writes art products and associations to flat TTrees (one row per
  object or pair, in stored order), and `art_physics.py compare` checks two such files row
  by row and draws before-and-after histograms with ratio panels, KS and chi2 tests. Run it
  with PyROOT from the experiment environment, where `lar` runs.
- `art_graph.py stage` builds the producer and consumer graph of one job from its
  `--debug-config` dump and `eventdump` product lists. `impact LABEL` lists what downstream
  modules and later stages read from one module, `check` reports wiring errors, and `diff`
  compares the graph of the base and the extracted build (exit 1 if different). See
  `skills/art-phlex-extract/references/chain-contract.md`.

## Where to run it

Until there is a container set-up for shared machines, run the agents **only on your own
computer**, against a local clone of the experiment repository. That is how both examples
were made.

- Do not run the agents on shared interactive machines (the DUNE GPVMs and similar). DUNE
  has asked people not to run Claude Code there, and those machines hold grid credentials
  and other users' files.
- Only the optional validator builds, and only when you allow it. Otherwise copy the patch to
  a machine that can build the code (for DUNE, an AL9 GPVM or a container with the release)
  and build, test and run the comparison there yourself.
- Two container routes have built and compared a LArSoft module (larreco `SpacePointSolver`,
  dunesw `v10_22_00d01`) with identical results:
  - **SL7** (`fnal-dev-sl7` from CVMFS): UPS `setup dunesw`, `mrb newDev`, `mrb g -t <tag>`,
    `mrb b`. Nothing needed fixing.
  - **EL9**: activate the release's Spack environment and build with plain CMake, replaying
    the release's own configure line from `<pkg>/.spack/spack-build-out.txt.gz` and its
    `spack-build-env.txt`. Three things matter: the release tarball's `CMakePresets.json`
    (pass `<pkg>_FW_DIR_INIT=config_data` and the other preset values), the release's real
    gcc instead of the Spack compiler wrapper, and `-Wno-error`, because the wrapper turns
    every `-Werror` into `-Wno-error`. At run time put `.` on `FHICL_FILE_PATH`: DUNE's tool
    manager re-reads the top-level FHiCL file through it, and UPS adds `.` but Spack does not.
    MPD refused larreco here: the LArSoft packages in the DUNE release come from the LArSoft
    Spack instance, so a DUNE-side solve cannot reuse them.
  - Compare before and after on the same platform. SL7 (gcc 12.1) and EL9 (gcc 12.5) builds
    of the same code differed in 2 of 96,391 charges at the 1e-10 level.
- A container without network access, usable on shared machines, is planned. This section
  will change when it exists.

### Local container setup used for these comparisons

The host is a WSL2 laptop (Intel i9-13900H, 20 logical CPUs visible to Linux). The agents
run on the host and use hosted models. Apptainer supplies the experiment environment;
`/cvmfs` is bound into it, and source, build areas and event files stay in the local home
directory. No GPVM is needed for this workflow.

`/cvmfs` is also where the agents find source. The UPS products on the DUNE and LArSoft
CVMFS repositories each have a `source/` directory, including externals such as Geant4 and
Wire-Cell Toolkit; the Spack installs have headers but no source. So a session that can read
`/cvmfs` has most of the code it needs without network access. The kit's settings add
`/cvmfs` for Claude Code, but Claude Code ignores that entry (and the allow rule) in a
workspace you have not trusted, which includes a first headless `claude -p` run. Pass
`--add-dir /cvmfs` on the command line to be sure. See
`skills/art-phlex-extract/references/source-on-cvmfs.md`.

The SL7 wrapper uses the CVMFS `fermilab/fnal-dev-sl7:latest` image with a clean environment.
The EL9 wrapper uses a local `fnal-dev-el9-spack.sif`. Both are in
`~/github/dune-mpd-local/scripts/` on the development machine. These are existing local
helpers, not files installed by this kit. Current ADCFilter and EL9 SpacePointSolver build
scripts default to `-j8`; the earlier dunereco timing runs used `-j20` and pinned `-j4`.
Build jobs are not the event job's thread count.

## Quick start

Clone the kit and set `KIT`. The agents stop if `KIT` is not set.

```bash
git clone git@github.com:DUNE/art-to-phlex-agents.git ~/github/art-to-phlex-agents
export KIT=~/github/art-to-phlex-agents
```

Then use one of the methods below. Method C needs no clone.

**Method A: start the agent in the kit.** Use this method for a first try.

1. Go to the kit directory.
2. Start Claude Code and give it access to the experiment repository:
   `claude --add-dir ~/github/dune/dunereco`
3. Tell the agent which package to look at, for example: "Run phase 1 on one module from
   `dunereco/HitFinderDUNE`."

**Method B: link the kit into the experiment repository.**

1. Run `$KIT/install.sh ~/github/dune/dunereco`.
2. Start your agent in the experiment repository.
3. Tell the agent to use the `art-phlex-orchestrate` skill.

`install.sh` makes symbolic links and adds them to `.git/info/exclude`, so `git status` in the
experiment repository stays clean. If a file already exists at a link path, the script stops.
Use `--force` to replace it. The script never replaces an existing `.claude/settings.local.json`,
even with `--force`, and refuses to follow a symbolic link that leads out of the project.

**Method C: install the kit as a Claude Code plugin.** No clone, no `KIT`, no links.

1. Add the DUNE marketplace and install the plugin:
   ```text
   /plugin marketplace add DUNE/marketplace
   /plugin install art-to-phlex@dune
   ```
   To try a local clone instead: `claude --plugin-dir ~/github/art-to-phlex-agents`.
2. Make the worktree yourself (`git -C <repo> worktree add <path> -b phlex-extract/<Module>
   <base>`), and a `phlex-notes/` directory next to it for the reports. Start Claude Code in
   the worktree with both directories added, and tell it to use the
   `art-to-phlex:art-phlex-orchestrate` skill:
   ```bash
   mkdir -p ../phlex-notes
   claude --add-dir /cvmfs --add-dir ../phlex-notes
   ```
   Without `--add-dir ../phlex-notes` the agents cannot write their reports, which sit
   outside the worktree on purpose.

The skills and agents find the kit through the plugin's install path. Reports go to
`phlex-notes/` next to the worktree (see [Where the reports go](#where-the-reports-go)),
because the install directory is replaced on every update. The kit's deny and ask rules come
from a hook, `hooks/guard.py`, that acts only in migration sessions: on a `phlex-extract/`
branch, in a kit checkout, in one of the kit's subagents, or with `ART_PHLEX_GUARD=1`. Start
the session in the worktree, so the branch name turns the rules on. Codex and other tools
still use Method B.

## Where the reports go

Each run writes its reports to a notes directory named `<repo>-<Module>`, in the first of
these places that applies:

1. `$PHLEX_NOTES/`, if you set `PHLEX_NOTES`;
2. `$KIT/runs/`, if the kit is a git clone (the usual case for Methods A and B);
3. `phlex-notes/` in the directory that holds the worktree, for example
   `~/github/dune/worktrees/phlex-notes/` (the plugin install).

Two files in it are written for reading at the end:

- `SUMMARY.md`, the shareable summary. It has no absolute paths, user names or host names
  (the manager checks it with `check_shareable.py`, and the reviewer checks it against the
  other reports). Paste it into the pull request description.
- `report.html`, a local page with the summary first and every report below it, linked to
  the files on your machine. Open it in a browser. Do not commit, publish or attach it.

When the summary review (`REVIEW-summary.md`) says `ship`, you can commit the change and push
the branch to your fork. A pull request against the experiment's repository waits for the
decision described in the hand-off's **Where the change goes** section.

## How a run works

Your main session is the **manager**. It picks the module, makes a git worktree, and gives
work to five subagents, and to two more if you allow building:

1. **Extractor** (`phlex-extractor`). Applies `art-phlex-extract` in the worktree and writes
   `MIGRATION_NOTES.md` in the notes directory (see [Where the reports go](#where-the-reports-go)).
2. **Verifier** (`phlex-verifier`). Applies `art-phlex-verify`, reads the change without
   compiling, and writes `VERIFICATION.md` with PASS, PASS WITH NOTES or FAIL.
3. **Reviewer** (`phlex-reviewer`). Reads the same diff as ordinary C++ (lifetimes, moved-from
   values, iterator invalidation, build files) and writes `REVIEW.md`.
4. **Tester** (`phlex-tester`). Applies `art-phlex-test` and writes Boost.Test unit tests for
   the extracted algorithm. Each expected value is traced from the original module, not taken
   from the new code. The reviewer then reviews the tests.
5. **Validator** (`phlex-validator`, optional). Only when you allow building: builds the base
   and the extracted version in a container, runs the unit tests and the comparison matrix,
   and writes `VALIDATION.md`. It never edits source.
6. **Analyzer** (`phlex-analyzer`, optional, after the validator). Writes a tech note
   (`analysis/technote.html`). Part 1 explains how the original module is meant to work,
   from its source and from running it, written before it reads the extractor's notes.
   Part 2 shows with plots, tables and the row-by-row comparison that the extraction
   reproduces it, and checks that a job reaches every moved code path. Every command, FHiCL
   file and script goes in `analysis/reproduce/` with a `reproduce.sh`. Its blocker and
   major findings go back to the extractor. Suggested by Brett Viren. Tried twice on
   SpacePointSolver; see [Analyzer tests](#analyzer-tests-2026-11-17-and-18).

7. **Units checker** (`phlex-units`). Runs alongside the verifier and reviewer. Writes
   `UNITS.md`: every boundary quantity, evidence for its current unit (or `unknown`), the
   applicable proposal decisions D1 to D8, product wrappers and shared conversion helpers.
   Phase 1 changes no units. An extraction that changes units, conversions or numeric types
   goes back to the extractor; other findings feed the binding plan. Pre-existing lossy
   conversions are recorded and preserved.

At the end the manager writes `SUMMARY.md`, the reviewer checks it (`REVIEW-summary.md`), and
the manager renders the local `report.html`; see [Where the reports go](#where-the-reports-go).

The verifier, reviewer and units checker read the source and write separate reports, so the
manager runs them in parallel. The units proposal is not yet adopted.
Blocker and major findings go back to the extractor. After two failed rounds the manager
stops and asks you. See [Models and cost](#models-and-cost) for which model each role uses.

The manager also writes the `art_compare.py` and `art_physics.py` commands for the
before-and-after comparison.

The agents never commit or push, and only the validator builds, and only when you allow it.
Without it you build both versions, run the unit tests and the comparison, and open the pull
request. Only the comparison and the tests you ran count as
validation; the agents' reviews are reviews. The manager suggests a commit message and the AI
disclosure: a trailer on every AI-assisted commit and one matching footer in the pull request.

```text
Generated-with: Claude Code (Opus 5.5)        last line of each commit message
🤖 Generated with Claude Code (Opus 5.5)      last line of the pull request
```

Use `Assisted-by` / `🤖 Assisted by` instead when you wrote or substantially reworked the
change. Do not use `Co-Authored-By` for an AI tool.

## Where the change goes

**To be decided.** A run ends with uncommitted changes in a local worktree of the art-era
repository and the reports in the notes directory. Whether those changes go anywhere,
and where, is a decision for the DUNE Software Lead and Code Management, not for the person running the kit.
The options are:

- **the Phlex-era repository only** (for example `DUNE/dune-pd-hd`): copy the
  framework-free algorithm and its tests there, and leave the art-era repository unchanged.
- **the art-era repository** (for example `dunereco`): a pull request with the thinner module
  and the algorithm, so the art module itself uses the extracted code. This is the current
  leaning for phase 1, since the result still runs in art and is checked against art.
- **neither yet**: keep the patch and the notes until phase 2.

Until they decide, do not open pull requests from a run. The manager's
hand-off ends with a **Where the change goes** section: the Phlex-era home from the binding
plan, the commands for each option, and the dependencies that must move first, all marked as
waiting for that decision. The agents never run those commands. Building, the unit tests and
the art comparison are still worth doing in the worktree, because they are how you know the
extraction is right wherever it ends up.

This stays manual until they are happy to automate it. When that changes, this
section and the manager skill will say so.

## Models and cost

Each subagent's model and reasoning effort are the `model:` and `effort:` lines in its file
in `agents/`. The manager is your own session, so it uses whatever model you started with.

| Role | Default | What we have seen |
|---|---|---|
| Manager | your session | Opus in the completed Claude runs; Codex continued the interrupted ADCFilter run |
| Extractor | `opus`, effort `high` | Sonnet needed two verifier rounds on the v0 example; Opus passed in one on three modules. The hardest step, so it keeps high effort |
| Verifier | `opus`, effort `medium` | 8 of 8 planted bugs (Oct); at medium effort, 4 of the 4 subtlest again at blocker or major (Nov). Sonnet and Haiku noticed all 4 but each rated one as minor, which turns a FAIL into a PASS WITH NOTES |
| Reviewer, extraction | `opus`, effort `medium` | reviews C++ lifetimes, ownership and build integration; Sonnet not tried yet |
| Reviewer, tests | `sonnet` (the manager starts it on Sonnet) | sent the SpacePointSolver tests back once, then passed them |
| Tester | `sonnet`, effort `high` | 25 and 22 traced test values; caught the verifier's arithmetic slip |
| Validator | `sonnet`, effort `medium` | runs container builds and comparisons; command failures need investigation |
| Analyzer | `opus`, effort `high` | two SpacePointSolver tests: 7.91 USD / 89 min and 9.48 USD / 120 min; found an unreached moved branch and a planted change in the build area |
| Units checker | `haiku`, effort `medium` | ADCFilter (fresh run): 14 rows, every unit cited, no phase-1 change, tick period honestly `unknown`; 0.02 USD |

The verifier test (2026-11-02) re-ran blind verifiers on the planted-bug copies: the control
and the four subtlest slips (log text, `float` literals, a dropped `reserve`, an unconditional
write). One run per model and effort, so read it as a direction, not a measurement:

| Verifier | Slips noticed | Rated blocker or major | API cost per run |
|---|---|---|---|
| Opus, medium | 4 of 4 | 4 of 4 | 1.65 USD |
| Sonnet, high | 4 of 4 | 3 of 4 | 0.82 USD |
| Sonnet, medium | 4 of 4 | 3 of 4 | 0.63 USD |
| Haiku, high | 4 of 4 | 3 of 4 | 0.31 USD |

The verdict depends on the severity, so the verifier stays on Opus. A cheap model is useful
as a second, different verifier: its findings can be added to Opus's, not used instead of
them. Higher effort did not help Sonnet here, and medium effort did not hurt Opus.

The verifier is meant to be independent of the extractor, and two copies of the same model
can share blind spots. For a stronger check, run the verifier step in a different tool (the
skill works in Codex and Antigravity as well).

To change models:

- for one run, tell the manager, for example "run the reviewer on Sonnet";
- for every run, edit the `model:` or `effort:` line in `agents/<role>.md`;
- for all subagents at once, set `CLAUDE_CODE_SUBAGENT_MODEL`.

The commit trailer names the model that wrote that commit. With the defaults, the extraction
commit is Opus and the tests commit is Sonnet.

**Cost of one run.** The fresh-clone run on `dunereco/HitFinderDUNE/NumberOfHitsFilter_module.cc`
(2026-10-06; extractor, verifier, two reviews, tester with one fix, Opus manager) took
17 minutes of model time and 27 minutes in total, and used about 5 USD at API prices: 4.46 USD
of Opus and 0.54 USD of Sonnet. On a subscription it used about a third of one five-hour
usage window. A larger module, or one that needs a second round, costs more. Opus did most
of the spending. The test review now runs on Sonnet; that run used Opus for it, so expect a
little less. A Sonnet reviewer for the extraction is the next saving to test.

A larger module costs more. The headless run on `larreco/SpacePointSolver` (2026-11-01; 540
lines plus helpers; extractor, verifier, review, tester, two test reviews, Opus manager) took
about 45 minutes and 11.46 USD at API prices: 9.74 USD of Opus and 1.72 USD of Sonnet, about 19.7
million tokens, 95% of them cache reads. Building and running the comparison matrix
afterwards took about an hour more in an SL7 container, most of it generating 40 test
events. A two-point planning heuristic is about 3 USD per module plus 1.5 USD per 100
lines of module source. It is not a validated cost model: fixtures, retries, cache reuse and
review effort can dominate source length. These are list-price equivalents reported by
Claude Code, not additional subscription invoices.

### Codex candidates to benchmark

The Claude agent YAML files do not configure Codex. Use the same role instructions and
edit scopes in separate Codex agent contexts. The following are proposed settings, checked
against the [official model guide](https://learn.chatgpt.com/docs/models) on 2026-11-02;
they have not been benchmarked on this kit.

| Role | Candidate | Effort |
|---|---|---|
| Manager, extraction reviewer, test reviewer, validator | GPT-6.1 Sol | medium |
| Extractor, tester | GPT-6.1 Sol | high |
| Verifier | GPT-6 Astra | medium |
| Units checker | GPT-6 Luna | high |

Start with the existing planted-defect suite and clean controls. Check severity as well as
detection before replacing the current verifier. A different model can reduce shared
assumptions, but does not prove independence. Escalate ambiguous units or calibration
questions; the smaller model must not invent policy or units.

### What the recorded cost means

The SPS stream records 19,707,496 tokens, including 18,651,692 cache-read tokens (94.64%).
Its three result records repeat the same cumulative $11.4620272; count that total once.
The first result took 41.94 minutes and still had work running. Reported turn durations
sum to 45.78 minutes; absolute start/end timestamps are absent, so use about 45 minutes
of agent work rather than an exact end-to-end wall time.

At standard short-context Sol API rates on 2026-11-02, the same aggregate token categories
would cost $6.46 with matching cache reuse, or $41.51 with uncached input. This is a
price-only illustration, not a Codex forecast or a bound. The mixed-role policy above has
not been priced from a real run; tokenization, context size, effort and retries differ.
See [API pricing](https://developers.openai.com/api/docs/pricing) and
[Codex pricing and usage](https://learn.chatgpt.com/docs/pricing). Subscription allowance,
credits and API-key billing are different; do not infer modules per window from API dollars.

For a scale estimate, trial 10 to 15 modules covering size, dependencies and rare options.
Record cost per accepted module, including failed attempts, cache use, fixes, container
time and human review. Separate cold setup from warm work and avoid charging the same
package build to every module. The older 594-module scenario ($5.7k, or $8.5k with an
assumed retry allowance) is an extrapolation from two runs, not a delivery forecast.

A local GPU does not accelerate hosted inference, C++ compilation or these CPU art/ROOT
jobs automatically. It could help a GPU-enabled physics module or a local language model;
either needs its own performance and equivalence checks.

### ADCFilter continuation (2026-11-02)

The Claude run stopped at its usage limit after 4.26 minutes and $1.39 list-equivalent,
before the units worker ran. Codex finished the extraction, with separate static verification,
C++ review and units inventory. This is a continuation, not a fresh model comparison.

- SL7 before/after builds succeed. The after-build took 82 seconds with eight jobs.
- All ten Boost.Test characterization cases pass, including Huffman input and the retained
  fractional pedestal-subtraction truncation.
- Before, after and repeated-before give identical decisions for ten events at thirteen
  thresholds. At `MinADC=4000`, nine pass and one fails; at `1000000`, all fail.
- Accepted event IDs and the ordered processed input IDs are checked. Changing the threshold
  changes acceptance, and both builds give the same missing-product exception and exit 1.
- `UNITS.md` has eleven entries, no unknown current units and no phase-1 blockers.
  D3 configuration for an ADC threshold remains an owner decision. No physical conversion
  helper is confirmed; one helper family is conditional on choosing a calibrated quantity.

The ordinary `standard_detsim_dune10kt_1x2x6.fcl` does not produce the raw digits needed here.
Keeping every output is insufficient. The release's `detsim_dune10kt_1x2x6_notpcsigproc.fcl`
produced `tpcrawdecoder:daq`: 30,720 raw digits per event, stored uncompressed. Two five-event
jobs took 248 and 246 seconds concurrently. The three scans took 59.48, 56.56 and 53.86
seconds, excluding earlier setup attempts. The matrix's RootOutput modules require
`dataTier` and `streamName` metadata in this release.

Reports and the full patch are local scratch artifacts in `runs/larevt-ADCFilter/`;
builds, jobs and per-event decisions are in `~/dune-dev/adc-validate/`. The module worktree
remains uncommitted.

### ADCFilter, fresh uninterrupted run (2026-11-02)

A second, fresh headless run on a new worktree at the same base, with all six workers and
no hand edits: **6.5 minutes and 5.19 USD** at list prices (Opus 4.48, Sonnet 0.69,
Haiku 0.02). Verifier PASS WITH NOTES (0 blocker, 0 major) and reviewer `ship` in one
round; 18 characterization cases, test review `ship`. The Haiku units checker wrote a
14-row `UNITS.md` with file and line evidence and no blocking finding, matching the
independent Codex inventory above.

Validated with the same harness: SL7 build 63 seconds, `ctest` passes, and the decisions
for ten events at thirteen thresholds are identical to the original build. Reports are in
`runs/larevt-ADCFilter-clean/` (local). Small modules cost more per line than the fit
below predicts (about 4 USD), because reading the kit is a fixed cost.

### Analyzer tests (2026-11-17 and 18)

Both runs were headless (`claude -p --agent phlex-analyzer`, Opus 5.5, effort high) on the
SpacePointSolver extraction, with the SL7 build areas from the hand validation.

- **Test 1, the real extraction** (7.91 USD, 89 min, 117 tool calls). It wrote part 1
  before reading the extractor's notes, ran 19 configurations in each build (16 from the
  hand validation and 3 of its own), and found all 17 that run identical row by row in 96
  branches, the 2 that throw identical, and the old positive control DIFFERENT. New: the
  two-view branch the extraction changed is reached by no job on FD 1x2x6 (major, needs a
  two-view sample), and the notes' claim that `Fit: false` writes only `pre` is wrong. With
  only three verdicts it said `could not analyse`; the skill now has
  `reproduces on reached paths`.
- **Test 2, a planted change** (9.48 USD, 120 min, 159 tool calls). The extracted build area
  was rebuilt with the convergence threshold changed from 1e-3 to 2e-3, and `VALIDATION.md`
  said only "built". The analyzer ran its own matrix, found DIFFERENT in 65 branches in
  production and every configuration that iterates more than once, added iteration-capped
  configurations that stayed identical, and traced the difference to one line in the build
  area that the worktree does not have. It reported a blocker to the manager, not the
  extractor, which is correct: the extraction itself was fine. The skill now makes that
  source check an explicit step, and the validator records each area's source state.
  (The build area's reflog named the branch `mutant`; the analyzer also found the change by
  diffing sources.)
- A headless run stops background shells 10 minutes after its last turn. Test 2's final
  `reproduce.sh` check was cut off that way; set `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`
  for analyzer runs.

## Safety

The agents read source code you did not write. A comment in that code can contain text aimed
at an agent. The kit tells every agent to treat source, comments, FHiCL and notes as data and
to report instructions it finds there.

`.claude/settings.json` reduces what a Claude Code session can do. It denies commits, pushes,
`gh`, Claude's web tools, common network and grid-copy commands, and reads of SSH keys, grid
proxies and Kerberos tickets. It asks before fetches, builds, compilers and inline
`python -c` or `bash -c` scripts. With Method B, `install.sh` links the same file in as
`.claude/settings.local.json` if the project has none. If it has one, the script tells you,
and you should merge the `permissions` block by hand.

These rules are a safety net, not a sandbox. A determined command can get round
pattern-matched rules, and Codex, Antigravity and other tools ignore this file. On shared
machines, see [Where to run it](#where-to-run-it).

## Limits

- The scripts use regular expressions. They point at lines worth reading and can miss
  unusual code. A clean result means nothing obvious was found.
- A review without a compiler can miss errors that a compiler would catch. Build and test
  before you use a result anywhere.
- The agents can be wrong in ways that look convincing: a confident report, a wrong number,
  a claim about an API that does not hold. The examples show each of these and how a second
  agent or a human caught it. Read the reports critically.
- Earlier runs covered two `dunereco` modules (`DisambigFromSpacePoints` twice,
  `NumberOfHitsFilter` once) and `larreco` `SpacePointSolver`, in Claude Code. Codex
  completed the interrupted `larevt` `ADCFilter` extraction and validation on 2026-11-02;
  this mixed continuation is not a fresh Codex cost or latency benchmark.
- Static review misses run-time faults. In the `SpacePointSolver` run all three reviewing
  agents read the line that makes the base module throw with `Fit: false`; only running that
  configuration found it. The Codex role policy above still needs a controlled benchmark.
- The guide is v0.1.alpha and parts of the Phlex API are still marked experimental. `NOTICE.md`
  records the guide commit the references come from.

## Examples

Both examples extract the same module, `dunereco/HitFinderDUNE/DisambigFromSpacePoints_module.cc`,
which did not change between the two runs. Comparing them shows what the kit changes did.

| | `examples/dunereco-DisambigFromSpacePoints-v0/` | `examples/dunereco-DisambigFromSpacePoints-v1/` |
|---|---|---|
| Date and kit | 2026-09-15, first version of the kit | 2026-10-04, current kit |
| Extractor model | Sonnet | Opus |
| First verifier round | FAIL: 1 major, 5 minor, 3 nit | PASS WITH NOTES: 0 major, 2 minor, 4 nit |
| Rounds to pass | 2 | 1 |
| Reviewer and tests | none | reviewer says ship; 10 characterization tests |
| Contract (13 items) | unchanged | unchanged |

Each folder holds the patch, the migration notes, the verifier reports, the framework contract
before and after, and the extractor's feedback on the kit. v1 also has the code review, the
tests and `VERIFICATION-rev2.md`, a delta review of one later change: `art::Ptr`s are now
resolved with `ptr.operator->()` instead of `&*ptr`. The model changed between the runs as well
as the kit, so not all of the improvement belongs to the kit.

v1 has been built and run (2026-10-17, Spack and MPD on EL9): `extraction-with-tests.patch`
applies to dunereco `v10_22_00d01`, the unit test passes, and the art output is identical
in all 8 configurations. A larreco `SpacePointSolver` run (2026-11-01, not in `examples/`)
was built in SL7 with `mrb` and compared over 40 single-particle events in 16 configurations
with `art_physics.py`: identical products and associations in all 14 that run, the same
exception in the 2 that throw, and DIFFERENT for a one-constant positive control.

`examples/verifier-mutation-test/` tests the verifier itself. Eight copies of the v1 extraction
each had one planted slip, and blind verifiers caught all eight at the exact line, with no false
alarm on an untouched control. The test also found a mistake the kit had accepted (the `&*ptr`
pattern above).

## Contributing

Open an issue or a pull request. If AI helped, add the trailer to each commit and the footer to
the pull request, as above. When the guide or Phlex changes, update
`skills/*/references/` and the commit recorded in `NOTICE.md`. The agents in
`maintainers/agents/` help with that: `docs-writer` keeps this README in step with the
skills, and `security-auditor` reviews the scripts and `install.sh` before a release.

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
LArSoft's hit finder.
