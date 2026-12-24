# Build LArSoft and DUNE code on your own machine

This guide takes you from a machine with nothing installed to a built module and a finished
`lar` job. It uses Fermilab's SL7 image, UPS, `mrb` and `lar`. You don't need it to run the
kit: building is optional.

You don't make a container. Fermilab publishes the image on CVMFS, and Apptainer starts it.

## 1. Install CVMFS and Apptainer (once)

You need Linux on an x86-64 machine, or Windows with WSL2, and administrator rights. The
commands below are for Ubuntu. For other systems, follow the official
[CVMFS](https://cvmfs.readthedocs.io/en/stable/cpt-quickstart.html) and
[Apptainer](https://apptainer.org/docs/admin/main/installation.html) guides.

**CVMFS** gives you the DUNE and LArSoft software:

```bash
wget https://cvmrepo.s3.cern.ch/cvmrepo/apt/cvmfs-release-latest_all.deb
sudo dpkg -i cvmfs-release-latest_all.deb
sudo apt-get update && sudo apt-get install -y cvmfs
sudo cvmfs_config setup
```

Put this in `/etc/cvmfs/default.local`. The last line is the size of the local cache in MB:

```text
CVMFS_CLIENT_PROFILE=single
CVMFS_HTTP_PROXY=DIRECT
CVMFS_REPOSITORIES=dune.opensciencegrid.org,larsoft.opensciencegrid.org,fermilab.opensciencegrid.org,singularity.opensciencegrid.org
CVMFS_QUOTA_LIMIT=20000
```

Then run `cvmfs_config probe`. Each repository should say `OK`. On WSL2 without systemd, run
`sudo cvmfs_config wsl2_start` after each restart of WSL.

**Apptainer** runs the container:

```bash
sudo apt-get install -y software-properties-common
sudo add-apt-repository -y ppa:apptainer/ppa
sudo apt-get update && sudo apt-get install -y apptainer
```

## 2. Check that it works

```bash
export KIT=~/github/art-to-phlex-agents
$KIT/skills/art-phlex-validate/scripts/build_and_compare.sh check v11_02_01d00 e28:prof
```

It starts the container, sets up the release and prints the versions. The last line should
be `check: OK`. The first time is slower, because CVMFS downloads what it needs.

## 3. Build by hand

Start a shell in the container. Run everything after this line inside it.

```bash
$KIT/skills/art-phlex-validate/scripts/sl7_shell.sh
```

The commands below build `larevt`. Change the release, package, repository and branch to
yours. The branch must be based on the version of the package in that release.

```bash
# Set up the release
source /cvmfs/dune.opensciencegrid.org/products/dune/setup_dune.sh
setup dunesw v11_02_01d00 -q e28:prof

# Make a development area
mkdir -p ~/art-phlex-builds/my-larevt && cd ~/art-phlex-builds/my-larevt
mrb newDev -q e28:prof
source localProducts_*/setup

# Get the code
cd $MRB_SOURCE
git clone https://github.com/LArSoft/larevt.git
mrb uc
git -C larevt checkout v11_00_02     # or your branch

# Build and test
cd $MRB_BUILDDIR
mrbsetenv
mrb b --generator ninja -j4
ctest -j4

# Run a job
lar -c my_job.fcl
```

- **After an edit,** in the same shell: `cd $MRB_BUILDDIR && ninja -j4`.
- **In a new shell,** start the container, set up the release, then run
  `source ~/art-phlex-builds/my-larevt/localProducts_*/setup`, `cd $MRB_BUILDDIR` and
  `mrbsetenv`.
- **To check that `lar` uses your build,** run `echo $CET_PLUGIN_PATH | cut -d: -f1`. The
  answer should be in your area.

## 4. Compare before and after an extraction

`build_and_compare.sh` runs the same steps for the original and the extracted module, and
compares them. It builds only if you allow it:

```bash
export ART_PHLEX_ALLOW_BUILD=1
BC=$KIT/skills/art-phlex-validate/scripts/build_and_compare.sh
AREA=~/art-phlex-builds/MyModule

$BC -C $AREA init <worktree> <base tag> MyModule v11_02_01d00 e28:prof
# edit $AREA/validate.env; add jobs to $AREA/fcl and deliberate mistakes to $AREA/controls
$BC -C $AREA setup
$BC -C $AREA all
```

`SKILL.md` in this directory's parent explains the jobs, the controls and how to read the
result. For another build location, set `ART_PHLEX_BUILD_ROOT`.

## Fermilab GPVMs

CVMFS is already there, and so is Apptainer
(`/cvmfs/oasis.opensciencegrid.org/mis/apptainer/current/bin/apptainer`); `sl7_shell.sh`
finds both, and shows `/exp` in the container. Build under `/exp`, not in your home
directory, and set `ART_PHLEX_BUILD_ROOT` to match. **Use the GPVMs only to build by hand. Do
not run the agents there** (see "Before you start" in the README). These scripts have not
been tested on a GPVM yet.

## If something goes wrong

| What you see | What to do |
|---|---|
| `/cvmfs/... is not available` | Run `cvmfs_config probe`. On WSL2, see step 1. |
| `GLIBC_2.33 not found` | Libraries from the host leaked in. Start the container with `sl7_shell.sh`. |
| `that is not the build under test` | `lar` found the release's copy of the module. Check `MODULE` in `validate.env` and that the build finished. |
| A build fails in files you did not change | The base probably doesn't belong to this release. |
