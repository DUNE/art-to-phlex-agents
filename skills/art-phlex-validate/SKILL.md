---
name: art-phlex-validate
description: Build an art module before and after its extraction in Fermilab's SL7 container (mrb and lar), run its unit tests, compare the art output, error cases and job logs, and prove the comparison can fail by breaking a copy on purpose. Optional and off by default. Use only when the human has allowed building, after the verifier and reviewer have passed an extraction, or when a person asks to set up a local build or validate an extracted module.
---

# Build and validate an extraction

Building is **optional and off by default**. It needs CVMFS and Apptainer, and it compiles
and runs code that an agent has just written. A run without it is still useful: it ends with
a verified change marked as not built, and the commands for the human.

## Before you build

Only the person running the session can allow building, by starting it like this:

```bash
ART_PHLEX_ALLOW_BUILD=1 claude --add-dir /cvmfs --add-dir ~/art-phlex-builds
```

- If `build_and_compare.sh` says building is off, stop and tell the human. Never set the
  variable yourself.
- In a kit run, only the validator runs these commands.
- If the machine has no CVMFS or Apptainer, point the human to
  `references/local-build.md`. Do not install anything yourself.

## Steps

`BC` below is `$KIT/skills/art-phlex-validate/scripts/build_and_compare.sh`. Write the path
out in each command. Run one command at a time in an area: a control changes the build copy
while it runs.

1. **Check the machine:** `BC check <release> <quals>`, for example
   `BC check v11_02_01d00 e28:prof`. It must end with `check: OK`.
2. **Make the area:**
   `BC -C ~/art-phlex-builds/<Module> init <worktree> <base> <Module> <release> <quals>`.
   The base must belong to that release: the tag of the package in it, or a branch that
   builds against it. Then edit `validate.env`; set
   `COMPARE`, and for data products list every value the module writes in `FLATTEN`. Without a
   `--field`, only the number of objects is compared, so the script refuses.
3. **Write the jobs** in `fcl/`, from the validation plan in `MIGRATION_NOTES.md`:
   - `run_<name>.fcl` must finish, and its output is compared. Start with the configuration
     production uses, then add one for each branch of the code.
   - `fail_<name>.fcl` is an error case. Its exit status and message are compared.
   - Use absolute paths for input files: each job runs in its own directory.
4. **Write the controls** in `controls/<name>.patch`, against the extracted files with
   `a/` and `b/` paths: at least three small, believable mistakes, in different parts of the
   algorithm. They are applied to the build copy, never to the worktree.
5. **Set up and run:** `BC -C <area> setup`, then `BC -C <area> all`. It ends with
   `ALL PASSED` or `NOT PASSED`.
   A large package can take longer than your tool's time limit: run it in the background with
   the output in a file, or run the steps of `all` one by one.

## Read the result

- **A pass covers only what the jobs exercised.** Read the fields and ranges in
  `compare/before-after/<config>/summary.md`. Check that events were compared, that the
  rows or decisions are not all empty or all the same, and which branches no job reaches.
- **`MISSED` for a control** means the jobs cannot see that mistake. Add a job that can, or
  report the gap. Do not swap in an easier control.
- **A control the unit tests miss** but the comparison catches is worth reporting: it shows
  where a unit test is missing.
- **`DIFFERENT` between `before` and `repeat`** means the module is not repeatable, so
  compare it another way before you blame the extraction.
- **`RESTORE FAILED`:** run `sync`, then `build extracted`, before anything else.
- `environment.txt` records the release, compiler and container image. Copy it into
  `VALIDATION.md`, without personal paths.

It does not cover the contract with other modules (`art_graph.py`), speed, memory use or
other detectors. Say so in the report.
