#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
source ./briefing.sh
bin="${FREEFALL_BIN:-$HOME/projects/freefall/target/release/freefall}"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
for policy in planner shared; do
  for mode in continuous solo sol step; do
    dest="$tmp/$policy/$mode"
    mkdir -p "$dest"
    SC2_BRIEF_MODE=$policy match_briefing "$mode" "$dest"
    if [[ "$policy" == shared ]]; then
      cmp "$dest/task.txt" tandem/task.txt
    fi
    if [[ "$mode" != sol ]]; then
      "$bin" --mode sandbox --no-mic --session-config offline.toml --print-context --context "$context" --prompt "$goal" "${planner_args[@]}" > "$dest/offer.txt"
    else
      cp "$dest/task.txt" "$dest/offer.txt"
    fi
    if [[ "$policy" == planner ]]; then
      if grep -Ei 'rush|failed push|regroup|four.barracks|16 workers|research is complete|attack the exposed expansion' "$dest/offer.txt"; then
        echo "Unexpected strategy in $mode" >&2
        exit 1
      fi
      if [[ "$mode" == continuous || "$mode" == step ]]; then
        grep -q 'Failed push' "$dest/planner-brief.txt"
      else
        [[ ! -e "$dest/planner-brief.txt" ]]
      fi
    fi
    if [[ "$mode" == continuous ]]; then
      grep -Fq -f operator.txt "$dest/offer.txt"
    fi
  done
  cmp "$tmp/$policy/continuous/task.txt" "$tmp/$policy/solo/task.txt"
  cmp "$tmp/$policy/continuous/task.txt" "$tmp/$policy/sol/task.txt"
done
echo "Verified planner-only and historical shared prompts offline."
