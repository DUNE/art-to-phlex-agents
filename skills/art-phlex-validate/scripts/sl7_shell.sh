#!/usr/bin/env bash
# Run a command (default: a shell) in Fermilab's SL7 image from CVMFS, in a clean environment.
#
#   sl7_shell.sh [COMMAND ARGS...]
#
# Optional settings, as environment variables:
#   SL7_IMAGE   image to start (default: fermilab/fnal-dev-sl7:latest on CVMFS)
#   APPTAINER   apptainer program (default: the one on PATH, then the one on CVMFS)
#   SL7_BINDS   extra directories to show in the container, separated by commas
#
# The host environment is dropped on purpose: a Spack or Conda LD_LIBRARY_PATH that leaks
# into SL7 stops root and lar with errors such as "GLIBC_2.33 not found".
set -euo pipefail

image=${SL7_IMAGE:-/cvmfs/singularity.opensciencegrid.org/fermilab/fnal-dev-sl7:latest}
for repo in singularity dune larsoft fermilab; do
  timeout 60 stat -t "/cvmfs/$repo.opensciencegrid.org/" >/dev/null 2>&1 || {
    echo "sl7_shell: /cvmfs/$repo.opensciencegrid.org is not available; is CVMFS set up?" >&2
    exit 3; }
done
[[ -e $image ]] || { echo "sl7_shell: no image at $image" >&2; exit 3; }

app=${APPTAINER:-$(command -v apptainer || true)}
[[ -n $app ]] || app=/cvmfs/oasis.opensciencegrid.org/mis/apptainer/current/bin/apptainer
[[ -x $app ]] || { echo "sl7_shell: apptainer not found; install it or set APPTAINER" >&2; exit 3; }

binds=/cvmfs
[[ -d /exp ]] && binds+=,/exp # build areas on the Fermilab GPVMs
[[ -n ${SL7_BINDS:-} ]] && binds+=,$SL7_BINDS

[[ $# -gt 0 ]] || set -- bash
exec env -i HOME="$HOME" USER="${USER:-$(id -un)}" TERM="${TERM:-dumb}" PATH=/usr/bin:/bin \
  "$app" exec --bind "$binds" --ipc --pid "$image" "$@"
