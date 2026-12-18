#!/usr/bin/env bash
# Copy the general skills the kit shares with the DUNE marketplace from their source.
#
#   maintainers/sync-shared-skills.sh [--check] [<marketplace-dir>]
#
# The marketplace (DUNE/marketplace) is the source of these skills; the kit carries copies
# so that it works without the marketplace (Codex, Methods A and B). Fix a shared skill in
# the marketplace first, then run this script and commit the result here.
#
# <marketplace-dir> defaults to $MARKETPLACE, then to ../marketplace next to the kit.
# --check copies nothing and exits 1 if any copy differs from its source.
# The marketplace commit of the last sync is written to maintainers/shared-skills.lock.
set -euo pipefail

check=0
if [[ "${1:-}" == --check ]]; then check=1; shift; fi

kit="$(CDPATH='' cd -- "$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/.." >/dev/null && pwd -P)"
market="${1:-${MARKETPLACE:-$kit/../marketplace}}"
if [[ ! -f "$market/.claude-plugin/marketplace.json" ]]; then
  echo "sync-shared-skills: $market is not a marketplace checkout; pass its path" >&2
  exit 2
fi
market="$(CDPATH='' cd -- "$market" >/dev/null && pwd -P)"

# skill name -> its directory in the marketplace
declare -A source=(
  [dune-pr-disclosure]=plugins/core/skills/dune-pr-disclosure
  [plain-language]=plugins/writing/skills/plain-language
  [explain-ste]=plugins/writing/skills/explain-ste
)

status=0
for skill in "${!source[@]}"; do
  from="$market/${source[$skill]}"
  to="$kit/skills/$skill"
  if [[ ! -d "$from" ]]; then
    echo "sync-shared-skills: missing in the marketplace: ${source[$skill]}" >&2
    exit 2
  fi
  if diff -r -q "$from" "$to" >/dev/null 2>&1; then
    echo "same     $skill"
    continue
  fi
  if (( check )); then
    echo "differs  $skill"
    diff -r -u "$to" "$from" || true
    status=1
  else
    rm -rf -- "$to"
    cp -R -- "$from" "$to"
    echo "copied   $skill"
  fi
done

if (( ! check )); then
  commit="$(git -C "$market" rev-parse --short HEAD 2>/dev/null || echo unknown)"
  dirty="$(git -C "$market" status --porcelain -- plugins 2>/dev/null | head -1)"
  {
    echo "# Marketplace commit the shared skills were last copied from."
    echo "# Written by maintainers/sync-shared-skills.sh; do not edit by hand."
    echo "marketplace ${commit}${dirty:+-dirty}"
  } > "$kit/maintainers/shared-skills.lock"
  echo "source   marketplace ${commit}${dirty:+-dirty}"
fi
exit "$status"
