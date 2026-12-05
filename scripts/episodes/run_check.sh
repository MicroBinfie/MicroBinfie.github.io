#!/bin/bash
# Claude (Opus 5.5, high effort) fact-checks every draft against its transcript.
#   OPUS=/path/to/launcher run_check.sh [ID …]      default: every draft
# OPUS is a headless Claude Code launcher for Bedrock's Claude Opus 5.5 taking
# [--effort E] [--tools T] [--budget USD] [--cwd DIR] PROMPT_FILE and printing Claude Code's JSON.
# A checked file that already exists is kept; delete it to check again.
set -euo pipefail
cd "$(dirname "$0")"
OPUS="${OPUS:?set OPUS to the Claude launcher}"
JOBS="${JOBS:-8}"
mkdir -p work/checkin work/checked
if [ $# -eq 0 ]; then
  for d in work/draft/*.json; do set -- "$@" "$(basename "$d" .md.json)"; done
fi
for id in "$@"; do
  case "$id" in ''|*[!0-9]*) printf 'Invalid episode ID: %s\n' "$id" >&2; exit 1 ;; esac
  { cat prompts/check.md; printf '\n\n# THE EPISODE\n\n'; cat "work/in/$id.md";
    printf '\n\n# THE DRAFT\n\n'; cat "work/draft/$id.md.json"; } > "work/checkin/$id.md"
done
printf '%s\n' "$@" | xargs -P "$JOBS" -I{} bash -c '
  launcher="$1"
  id="$2"
  output="work/checked/$id.json"
  [ -s "$output" ] && exit 0
  temporary="$(mktemp "work/checked/$id.XXXXXX")" || exit 1
  trap '\''rm -f "$temporary"'\'' EXIT
  if "$launcher" --effort high --tools "" --budget 3 --cwd "$PWD" "work/checkin/$id.md" \
      > "$temporary" 2> "work/checked/$id.err" && [ -s "$temporary" ]; then
    mv "$temporary" "$output" || exit 1
    printf "ok   %s\n" "$id"
  else
    printf "FAIL %s\n" "$id" >&2
    exit 1
  fi' _ "$OPUS" "{}"
