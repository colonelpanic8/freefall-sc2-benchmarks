#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
case "${1:-}" in
  pair) modes=(continuous solo);;
  continuous|solo|step) modes=("$1");;
  *) echo "Usage: $0 {pair|continuous|solo|step} [seconds, default 720]" >&2; exit 2;;
esac
seconds=${2:-720}
[[ "$seconds" =~ ^[1-9][0-9]*$ ]] || exit 2
bin="${FREEFALL_BIN:-$HOME/projects/freefall/target/release/freefall}"
game="${SC2_HOME:-$HOME/.local/share/freefall/starcraft}"
[[ -x "$bin" && -x "$game/play.sh" && -s prepare.txt && -s controls.txt ]] || {
  echo 'Check FREEFALL_BIN, SC2_HOME, prepare.txt and controls.txt' >&2
  exit 1
}
id="ff-sc2-$(date -u +%Y%m%d-%H%M%S)-$RANDOM"
echo "Each game uses a metered Skydive session. Planner runs use local Codex with full access."
agent-workspace-linux workspace start --id "$id" --ack-hidden-workspace --width 1280 --height 720 --purpose "Screen-only StarCraft II comparison" >/dev/null
trap 'agent-workspace-linux workspace stop --id "$id" >/dev/null' EXIT
export WORKSPACE_ID="$id"
outputs=()
for mode in "${modes[@]}"; do
  out="${id#ff-sc2-}-$mode"
  echo "Saving $mode in $PWD/$out"
  bash timed.sh "$mode" "$seconds" "$out"
  python3 analyze.py "$out"
  python3 conversation.py "$out"
  "$game/.venv/bin/python" metrics.py "$out"
  outputs+=("$out")
done
if (( ${#outputs[@]} == 2 )); then
  cmp "${outputs[0]}/task.txt" "${outputs[1]}/task.txt"
  cmp "${outputs[0]}/binary.txt" "${outputs[1]}/binary.txt"
  python3 compare.py "${outputs[0]}" "${outputs[1]}" "${id#ff-sc2-}-comparison.html"
fi
