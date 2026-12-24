#!/usr/bin/env bash
# Build an art module before and after its extraction, and compare the two.
#
#   build_and_compare.sh check RELEASE QUALS     test CVMFS, the container and the release
#   build_and_compare.sh -C AREA COMMAND [ARGS]
#
#   init WORKTREE BASE MODULE RELEASE QUALS      make AREA/validate.env, fcl/ and controls/
#   setup                      make the two mrb areas: base (BASE) and extracted
#   sync                       copy the worktree's changes to the extracted area
#   build base|extracted       build one area; fail on compiler warnings or errors
#   test                       run the unit tests in the extracted area
#   run base|extracted OUT [CONFIG...]     run fcl/*.fcl with that build, into AREA/OUT
#   compare A B [CONFIG...]    compare the output of the run_* configurations
#   errors A B                 compare exit status and messages of the fail_* configurations
#   logs A B                   compare the job logs of the run_* configurations
#   control NAME               break the extracted copy with controls/NAME.patch, check that
#                              the comparison notices, then restore it
#   all                        everything from sync on, with a repeat of base and every control
#
# Building is off unless the person who starts the session sets ART_PHLEX_ALLOW_BUILD=1.
# Agents must not set it. AREA must be under ART_PHLEX_BUILD_ROOT (default
# ~/art-phlex-builds). The worktree is only read. See references/local-build.md.
set -uo pipefail
allow=${ART_PHLEX_ALLOW_BUILD:-0}
root=$(readlink -m "${ART_PHLEX_BUILD_ROOT:-$HOME/art-phlex-builds}")
self=$(readlink -f "${BASH_SOURCE[0]}")
here=$(dirname "$self")
in_container=0

usage() { sed -n '2,23s/^# \{0,1\}//p' "$self" >&2; exit 2; }
die() { echo "build_and_compare: $*" >&2; exit 1; }
under_root() { case $(readlink -m "$1") in "$root"/?*) ;; *) die "$1 is not under $root";; esac; }
need_allow() {
  [[ $allow = 1 ]] || die "building is off. The person running the session can allow it by" \
    "starting it with ART_PHLEX_ALLOW_BUILD=1"
}
dune_setup() { # dune_setup RELEASE QUALS
  source /cvmfs/dune.opensciencegrid.org/products/dune/setup_dune.sh >/dev/null &&
    setup dunesw "$1" -q "$2" || die "cannot set up dunesw $1 -q $2"
}

[[ ${1:-} = --in-container ]] && { in_container=1; shift; }
if [[ ${1:-} = check ]]; then
  [[ $# = 3 ]] || usage
  if [[ $in_container = 0 ]]; then
    exec "$here/sl7_shell.sh" bash "$self" --in-container "$@"
  fi
  set +u # the UPS setup scripts read unset variables
  dune_setup "$2" "$3"
  image=${APPTAINER_CONTAINER:-unknown}
  echo "system:   $(cat /etc/redhat-release)"
  echo "image:    $(readlink -f "$image" 2>/dev/null || echo "$image")"
  echo "release:  dunesw $2 -q $3"
  echo "larsoft:  ${LARSOFT_VERSION:-not set}"
  echo "compiler: $(g++ --version | head -1)"
  command -v mrb >/dev/null || type mrb >/dev/null 2>&1 || die "mrb is not set up"
  command -v lar >/dev/null || die "lar is not set up"
  echo "check: OK"
  exit 0
fi

[[ ${1:-} = -C && $# -ge 3 ]] || usage
area=$(readlink -m "$2"); cmd=$3; shift 3
under_root "$area"

if [[ $cmd = init ]]; then
  [[ $# = 5 ]] || usage
  [[ -e $area/validate.env ]] && die "$area/validate.env already exists"
  worktree=$(readlink -f "$1")
  sha=$(git -C "$worktree" rev-parse --verify -q "$2^{commit}") || die "no commit $2 in $1"
  repo=$(git -C "$worktree" rev-parse --path-format=absolute --git-common-dir) || exit 1
  package=$(sed -n -E 's/^ *project\( *([A-Za-z0-9_]+).*/\1/Ip' "$worktree/CMakeLists.txt" | head -1)
  [[ -n $package ]] || die "cannot read the package name from $worktree/CMakeLists.txt"
  mkdir -p "$area"/{fcl,controls} || exit 1
  {
    echo "# Settings for build_and_compare.sh. Bash syntax."
    printf '%s=%q\n' PACKAGE "$package" MODULE "$3" WORKTREE "$worktree" REPO "$repo" \
      BASE "$sha" RELEASE "$4" QUALS "$5" BASE_AREA "$area/base" \
      EXTRACTED_AREA "$area/extracted" TEST "$3"
    cat <<'E'
# TEST above is the ctest -R pattern of the unit tests.
# What to compare: products (data products, row by row) or triggers (filter decisions).
COMPARE=
# For products: a bash array of art_physics.py flatten options. List every value the module
# writes: a product without a --field is compared by number of objects only. For example
# FLATTEN=(--branch 'sp=recob::SpacePoints_spsolve__SPS.' --field 'sp:x=o.position().X()')
FLATTEN=()
# Extra lar options. Each job must write art.root, by this option or in its FHiCL file.
LAR_ARGS=(-o art.root)
# The run_* configurations each control runs; empty means all of them.
CONTROL_CONFIGS=()
# Jobs at a time, and cores for each build.
MAX_JOBS=1
CORES=4
E
  } >"$area/validate.env"
  echo "made $area/validate.env: set COMPARE, then add fcl/run_*.fcl, fcl/fail_*.fcl and controls/*.patch"
  exit 0
fi

[[ -f $area/validate.env ]] || die "no $area/validate.env (run init first)"
source "$area/validate.env"
for v in PACKAGE MODULE WORKTREE REPO BASE RELEASE QUALS BASE_AREA EXTRACTED_AREA TEST; do
  [[ -n ${!v:-} ]] || die "$v is empty in validate.env"
done
under_root "$BASE_AREA"; under_root "$EXTRACTED_AREA"
copy=$EXTRACTED_AREA/srcs/$PACKAGE

area_of() {
  case $1 in base) echo "$BASE_AREA";; extracted) echo "$EXTRACTED_AREA";;
  *) die "say base or extracted, not '$1'";; esac
}
configs() { # configs PATTERN: names of the matching fcl files
  local f
  for f in "$area"/fcl/$1.fcl; do [[ -f $f ]] && basename "$f" .fcl; done
}
# A job log without times, memory use, timing tables and addresses.
clean_log() {
  grep -v -E '^%MSG|^(Time|Mem|Trig)Report|^Begin proc|^[0-9]+-|TFile::Append|Vm(Peak|HWM)' "$1" |
    grep -v -E ' [0-9]{1,2}-[A-Z][a-z]{2}-[0-9]{4} |( +[0-9][0-9.e+-]*){6} *$' |
    sed -E 's/0x[0-9a-f]+/PTR/g'
}
# Without a --field, art_physics.py compares only how many objects there are, not their values.
check_compare_settings() {
  local i tree option value
  case ${COMPARE:-} in
  triggers) return;;
  products) ;;
  *) die "set COMPARE in validate.env to products or triggers";;
  esac
  [[ ${#FLATTEN[@]} -gt 0 ]] || die "FLATTEN is empty in validate.env"
  local -A has_field=()
  local trees=()
  for ((i = 0; i < ${#FLATTEN[@]}; i++)); do
    option=${FLATTEN[i]%%=*}; value=${FLATTEN[i]#*=}
    case $option in --branch | --field) ;; *) continue;; esac
    [[ ${FLATTEN[i]} = "$option"=* ]] || value=${FLATTEN[++i]:-}
    if [[ $option = --field ]]; then has_field[${value%%:*}]=1; else trees+=("${value%%=*}"); fi
  done
  for tree in ${trees[@]+"${trees[@]}"}; do
    [[ -n ${has_field[$tree]:-} ]] ||
      die "FLATTEN has no --field for '$tree', so only the number of objects would be compared"
  done
}
messages() { clean_log "$1" | grep -A8 -E '^----|rror|xception'; }

sync_sources() {
  local f n=0
  [[ -d $copy/.git ]] || die "no sources at $copy (run setup first)"
  while read -r f; do
    n=$((n + 1))
    if [[ ! -f $WORKTREE/$f ]]; then
      [[ ! -e $copy/$f ]] || die "the extraction removed $f; remove it from $copy too"
      continue
    fi
    mkdir -p "$copy/$(dirname "$f")"
    cmp -s "$WORKTREE/$f" "$copy/$f" || cp -v "$WORKTREE/$f" "$copy/$f" || die "cannot copy $f"
  done < <({ git -C "$WORKTREE" diff --no-renames --name-only "$BASE"
             git -C "$WORKTREE" ls-files -o --exclude-standard; } | sort -u)
  [[ $n -gt 0 ]] || die "the worktree has no changes against $BASE: nothing to test"
  diff -r -q --exclude=.git "$WORKTREE" "$copy" || die "the build copy differs from the worktree"
  echo "sync: $n changed files; the build copy matches the worktree"
}

if [[ $in_container = 0 ]]; then
  me() { "$self" -C "$area" "$@"; }
  case $cmd in
  setup | build | test | run | control | all) need_allow;;
  esac
  case $cmd in compare | control | all) check_compare_settings;; esac
  case $cmd in
  sync) sync_sources;;
  setup | build | test | run | compare)
    exec "$here/sl7_shell.sh" env ART_PHLEX_ALLOW_BUILD="$allow" ART_PHLEX_BUILD_ROOT="$root" \
      bash "$self" --in-container -C "$area" "$cmd" "$@";;
  errors)
    [[ $# = 2 ]] || usage
    bad=0; n=0
    for c in $(configs 'fail_*'); do
      n=$((n + 1))
      a=$(cat "$area/$1/$c/exit_status") && b=$(cat "$area/$2/$c/exit_status") || { bad=1; continue; }
      if [[ $a = "$b" && $(messages "$area/$1/$c/job.log") = "$(messages "$area/$2/$c/job.log")" ]]; then
        echo "$c: exit $a, same messages"
      else
        echo "$c: DIFFERENT (exit $a, $b)"; bad=1
      fi
    done
    echo "errors: $n configurations"; exit $bad;;
  logs)
    [[ $# = 2 ]] || usage
    bad=0
    for c in $(configs 'run_*'); do
      [[ -f $area/$1/$c/job.log && -f $area/$2/$c/job.log ]] || { echo "$c: no log"; bad=1; continue; }
      if d=$(diff <(clean_log "$area/$1/$c/job.log") <(clean_log "$area/$2/$c/job.log")); then
        echo "$c: log same"
      else
        echo "$c: log DIFFERENT"; head -4 <<<"$d" | cut -c1-160; bad=1
      fi
    done
    exit $bad;;
  control)
    name=${1:?control NAME}; patch=$area/controls/$name.patch
    [[ -f $patch ]] || die "no $patch"
    sync_sources || exit 1
    restore() {
      if (sync_sources) && me build extracted && me test >"$area/test_restored.log" 2>&1; then
        echo "control $name: restored, unit tests pass"
      else
        echo "build_and_compare: RESTORE FAILED: run sync and 'build extracted' first" >&2; exit 1
      fi
    }
    trap restore EXIT
    patch -d "$copy" -p1 --no-backup-if-mismatch <"$patch" || die "the patch does not apply"
    me build extracted || die "control $name did not build, so it tests nothing"
    me test >"$area/test_$name.log" 2>&1 && unit=missed || unit=caught
    list=(${CONTROL_CONFIGS[@]+"${CONTROL_CONFIGS[@]}"})
    [[ ${#list[@]} -gt 0 ]] || mapfile -t list < <(configs 'run_*')
    me run extracted "control_$name" "${list[@]}" || die "control $name: a job failed"
    me compare before "control_$name" "${list[@]}" >"$area/control_$name.txt"
    case $? in 0) result=MISSED;; 3) result=caught;; *) result="COULD NOT COMPARE";; esac
    echo "control $name: unit tests $unit, comparison $result"
    grep DIFFERENT "$area/control_$name.txt" | head -5
    [[ $result = caught ]]; exit;;
  all)
    failed=0
    step() {
      echo "== $*"
      me "$@" || { failed=1; echo "build_and_compare: FAILED: $*"; return 1; }
    }
    "$self" check "$RELEASE" "$QUALS" | tee "$area/environment.txt"
    [[ ${PIPESTATUS[0]} = 0 ]] || exit 1
    step sync && step build base && step build extracted || exit 1
    mapfile -t runs < <(configs 'run_*')
    [[ ${#runs[@]} -gt 0 ]] || die "no fcl/run_*.fcl: nothing to compare"
    step test
    step run base before; step run extracted after; step run base repeat "${runs[@]}"
    step compare before after; step compare before repeat
    step errors before after; step logs before after
    n=0
    for p in "$area"/controls/*.patch; do
      [[ -f $p ]] && { n=$((n + 1)); step control "$(basename "$p" .patch)"; }
    done
    [[ $n -gt 0 ]] || { echo "build_and_compare: FAILED: no controls"; failed=1; }
    [[ $failed = 0 ]] && echo "build_and_compare: ALL PASSED" ||
      echo "build_and_compare: NOT PASSED, see the FAILED lines"
    exit $failed;;
  *) usage;;
  esac
  exit
fi

# --- From here on, inside the container ---
case $cmd in compare) ;; *) need_allow;; esac
set +u # the UPS setup scripts read unset variables
dune_setup "$RELEASE" "$QUALS"
use_area() {
  source "$1"/localProducts_*/setup >/dev/null && cd "$MRB_BUILDDIR" && mrbsetenv >/dev/null ||
    die "cannot set up $1"
}

case $cmd in
setup)
  for which in base extracted; do
    dir=$(area_of $which)
    if [[ -d $dir/srcs/$PACKAGE ]]; then
      echo "$which: exists at $(git -C "$dir/srcs/$PACKAGE" describe --tags --always)"; continue
    fi
    (mkdir -p "$dir" && cd "$dir" && mrb newDev -q "$QUALS" >/dev/null &&
      source localProducts_*/setup >/dev/null && cd "$MRB_SOURCE" &&
      git clone -q --no-checkout "$REPO" "$PACKAGE" && git -C "$PACKAGE" checkout -q -B validate "$BASE" &&
      mrb uc >/dev/null && echo "$which: made at $BASE") || die "setup of $which failed"
  done;;
build)
  dir=$(area_of "${1:-}") || exit 1
  log=$area/build_$1.log
  if [[ $1 = base ]]; then
    src=$dir/srcs/$PACKAGE
    [[ -d $src/.git && -z $(git -C "$src" status --porcelain) ]] &&
      git -C "$src" diff --quiet "$BASE" HEAD || die "the base sources are not a clean $BASE"
  fi
  use_area "$dir"
  if [[ -f build.ninja ]]; then ninja -j"$CORES" >"$log" 2>&1
  else mrb b --generator ninja -j"$CORES" >"$log" 2>&1; fi
  status=$?
  grep -m5 -E 'warning:|error:|FAILED' "$log" && status=1
  echo "build $1: exit $status ($log)"; exit $status;;
test)
  use_area "$EXTRACTED_AREA"
  ctest -R "$TEST" --no-tests=error --output-on-failure;;
run)
  dir=$(area_of "${1:-}") || exit 1
  out=$area/${2:?OUT}; under_root "$out"; shift 2
  use_area "$dir"
  export FHICL_FILE_PATH=$area/fcl:$FHICL_FILE_PATH
  # Without this check, a set-up mistake could compare the release with itself.
  lib=
  IFS=: read -r -a plugin_dirs <<<"$CET_PLUGIN_PATH"
  for d in "${plugin_dirs[@]}"; do
    for f in "$d"/*_"$MODULE"_module.so; do [[ -f $f ]] && { lib=$f; break 2; }; done
  done
  echo "module library: ${lib:-not found}"
  [[ -n $lib && $(readlink -f "$lib") = "$(readlink -f "$dir")"/* ]] || die "that is not the build under test"
  [[ $# -gt 0 ]] || mapfile -t all_configs < <(configs '*')
  [[ $# -gt 0 ]] || set -- "${all_configs[@]}"
  [[ $# -gt 0 ]] || die "no configurations in $area/fcl"
  for c in "$@"; do
    [[ -f $area/fcl/$c.fcl ]] || die "no $area/fcl/$c.fcl"
    mkdir -p "$out/$c"
    rm -f -- "${out:?}/${c:?}/art.root" "${out:?}/${c:?}/exit_status"
    (cd "$out/$c" || exit; start=$SECONDS
      lar -c "$c.fcl" "${LAR_ARGS[@]}" >job.log 2>&1; echo $? >exit_status
      echo "$c: exit $(cat exit_status), $((SECONDS - start)) s") &
    while [[ $(jobs -r | wc -l) -ge ${MAX_JOBS:-1} ]]; do sleep 0.3; done
  done
  wait
  bad=0
  for c in "$@"; do [[ $c != run_* || $(cat "$out/$c/exit_status") = 0 ]] || bad=1; done
  exit $bad;;
compare)
  [[ $# -ge 2 ]] || usage
  first=$area/$1; second=$area/$2; pair=$1-$2; shift 2
  [[ $# -gt 0 ]] || mapfile -t all_configs < <(configs 'run_*')
  [[ $# -gt 0 ]] || set -- "${all_configs[@]}"
  [[ $# -gt 0 ]] || die "nothing to compare"
  export PYTHONDONTWRITEBYTECODE=1
  physics=$here/../../art-phlex-extract/scripts/art_physics.py
  case ${COMPARE:-} in
  triggers) python3 "$here/compare_triggers.py" "$first" "$second" "$@";;
  products)
    result=0
    for c in "$@"; do
      o=$area/compare/$pair/$c; mkdir -p "$o"; rm -f -- "${o:?}/summary.md"
      { python3 "$physics" flatten "$first/$c/art.root" -o "$o/a.root" "${FLATTEN[@]}" &&
        python3 "$physics" flatten "$second/$c/art.root" -o "$o/b.root" "${FLATTEN[@]}" &&
        python3 "$physics" compare "$o/a.root" "$o/b.root" --out "$o"; } >"$o/log" 2>&1
      status=$?
      verdict=$(tail -1 "$o/summary.md" 2>/dev/null)
      echo "$c: ${verdict:-could not compare, see $o/log}"
      rm -f -- "${o:?}/a.root" "${o:?}/b.root"
      case $verdict in
      *DIFFERENT*) [[ $result = 0 ]] && result=3;;
      *IDENTICAL*) [[ $status = 0 ]] || result=1;;
      *) result=1;;
      esac
    done
    exit $result;;
  esac;;
*) usage;;
esac
