#!/usr/bin/env bash
# Run from the repo root. Emit JSON evidence on stdout; Jekyll logs to stderr.
set -euo pipefail
base=${1:?Usage: review-archive.sh BASELINE [CANDIDATE [--negative-control]]}
candidate=${2:-HEAD}
if (( $# > 3 )) || { (( $# == 3 )) && [[ $3 != --negative-control ]]; }; then
  printf '%s\n' 'Usage: review-archive.sh BASELINE [CANDIDATE [--negative-control]]' >&2
  exit 2
fi
checked=$(git rev-parse --verify "$candidate^{commit}")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/source"
git archive "$checked" | tar -x -C "$work/source"
(
  cd "$work/source"
  BUNDLE_FROZEN=true JEKYLL_ENV=production bundle _2.6.3_ exec jekyll build --config _config.yml,.foundry/pages-mounted.yml --destination "$work/site" >&2
)
if (( $# == 3 )); then
  python3 "$work/source/.foundry/check_archive.py" "$work/site" --baseline "$base" --candidate "$checked" --negative-control
else
  python3 "$work/source/.foundry/check_archive.py" "$work/site" --baseline "$base" --candidate "$checked"
fi
