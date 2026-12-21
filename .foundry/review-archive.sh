#!/usr/bin/env bash
# Run from the repo root. Emit JSON evidence on stdout; Jekyll logs to stderr.
set -euo pipefail
usage='Usage: review-archive.sh BASELINE [CANDIDATE [--custom-root] [--negative-control]]'
base=${1:?$usage}
candidate=${2:-HEAD}
overlay=pages-mounted.yml
mode=
negative=
if (( $# >= 2 )); then shift 2; else shift; fi
for option; do
  case "$option" in
    --custom-root)
      [[ -z $mode ]] || { printf '%s\n' "$usage" >&2; exit 2; }
      mode=$option
      overlay=pages-custom-root.yml
      ;;
    --negative-control)
      [[ -z $negative ]] || { printf '%s\n' "$usage" >&2; exit 2; }
      negative=$option
      ;;
    *) printf '%s\n' "$usage" >&2; exit 2 ;;
  esac
done
checked=$(git rev-parse --verify "$candidate^{commit}")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/source"
git archive "$checked" | tar -x -C "$work/source"
(
  cd "$work/source"
  BUNDLE_FROZEN=true JEKYLL_ENV=production bundle _2.6.3_ exec jekyll build --config _config.yml,.foundry/"$overlay" --destination "$work/site" >&2
)
python3 "$work/source/.foundry/check_archive.py" "$work/site" \
  --baseline "$base" --candidate "$checked" ${mode:+"$mode"} ${negative:+"$negative"}
