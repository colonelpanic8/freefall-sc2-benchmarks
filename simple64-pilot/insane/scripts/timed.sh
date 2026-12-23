#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
mode="${1:?continuous, solo, step}"
duration="${2:-720}"
out="${3:-$mode}"
workspace="${WORKSPACE_ID:?Run benchmark.sh to create an isolated X11 desktop}"
seed="${SC2_SEED:-71883}"
[[ "$seed" =~ ^[0-9]{1,9}$ ]]
bin="${FREEFALL_BIN:-$HOME/projects/freefall/target/release/freefall}"
game="${SC2_HOME:-$HOME/.local/share/freefall/starcraft}"
aw() { local op=$1; shift; agent-workspace-linux workspace "$op" --id "$workspace" "$@"; }
status=$(aw status)
jq -e --arg id "$workspace" '.ready and .width==1280 and .height==720 and .id==$id' <<< "$status" >/dev/null
export DISPLAY=$(jq -r .display <<< "$status")
export XAUTHORITY=$(jq -r .xauthority_path <<< "$status")
[[ -s "$XAUTHORITY" && -n "$DISPLAY" && -x "$bin" && -s prepare.txt && -x "$game/play.sh" ]]
export XDG_SESSION_TYPE=x11 YDOTOOL_SOCKET="$PWD/disabled-input-socket"
unset WAYLAND_DISPLAY SWAYSOCK HYPRLAND_INSTANCE_SIGNATURE NIRI_SOCKET
[[ "$out" =~ ^[a-z0-9_-]+$ && "$duration" =~ ^[1-9][0-9]*$ ]]
mkdir "$out"
: > "$out/config.toml"
cwd=$(realpath "$out")
view() { aw active-window | jq -er '.active_window | select(.title=="Starcraft Viewer" and .geometry.x==0 and .geometry.y==0 and .geometry.width==1280 and .geometry.height==720) | .pid'; }
if view >/dev/null 2>&1; then echo "A previous game is still here" >&2; exit 1; fi
context="$(cat controls.txt)

Pregame strategy brief (advisory, adjust to the screen):
$(sed '/^[*][*]Sources[*][*]/,$d' prepare.txt)"
goal='Play StarCraft II as Terran to win the skirmish. Use the opening brief to develop an economy, train Marines, attack and reinforce. Adapt if attacked first. React to the live screen. Continue until the match or session ends. Use only the visible window, mouse and keyboard. No game API or external input scripts.'
printf '%s\n%s\n' "$context" "$goal" > "$out/task.txt"
sha256sum "$bin" > "$out/binary.txt"
args=(--mode linux --no-mic --no-wake-word --no-hyprland-bindings --fps 10 --reasoning-effort none --session-config "$cwd/config.toml" --timeout "$duration" --trace "$cwd/trace.jsonl" --context "$context" --prompt "$goal")
case "$mode" in
 solo) args+=(--no-planner);;
 continuous|step) args+=(--planner --planner-mode "$mode" --planner-tools full --planner-interval 10 --planner-instructions 'Research is complete. The operator already sees controls and the strategy brief. Lead with a short actionable opening immediately. During play focus on the screen, timings, avoiding idle workers or buildings, and when to attack. Use web only if stuck. For fair play only Skydive may send game input. Do not use game APIs, inspect local state or replays, or automate gameplay.');;
 *) exit 1;;
esac
printf '%s\n' "$seed" > "$out/seed.txt"
printf '%s\n' cheat_insane > "$out/difficulty.txt"
aw launch -- bash -c 'cd "$1" && umask 077 && export SC2_SEED="$3" SC2_DIFFICULTY=cheat_insane && exec ./play.sh > "$2" 2>&1' start "$game" "$cwd/game.log" "$seed" > "$out/app.json"
for i in {1..180}; do
  if appid=$(view 2>/dev/null); then break; fi
  sleep .2
done
[[ -n "$appid" ]] || { tail -12 "$out/game.log";exit 1; }
sleep .65
finish_game() {
  if [[ "$appid" = "$(view 2>/dev/null || true)" ]]; then
    aw key F4 >/dev/null || true
  fi
  for i in {1..40}; do
    if ! kill -0 "$appid" 2>/dev/null; then break; fi
    sleep .25
  done
  replay=$(sed -n 's/^Wrote replay to: //p' "$out/game.log"|tail -1)
  if [[ -f "$replay" ]]; then cp "$replay" "$out/game.SC2Replay"; fi
}
trap finish_game EXIT
trap 'echo "Interrupted $(date -Iseconds)" >&2; exit 143' TERM INT HUP
aw key Pause >/dev/null
sleep .25
aw screenshot --output "$cwd/start.png" >/dev/null
[[ "$appid" = "$(view)" ]] || exit 1
date -Iseconds
aw key Pause >/dev/null
stdbuf -oL -eL "$bin" "${args[@]}" > "$out/freefall.log" 2>&1 &
pid=$!
start=$SECONDS
next=1
while kill -0 "$pid" 2>/dev/null; do
  if ! kill -0 "$appid" 2>/dev/null; then kill -INT "$pid" 2>/dev/null || true;break;fi
  if ((SECONDS-start>=next)); then
    timeout 6s agent-workspace-linux workspace screenshot --id "$workspace" --output "$cwd/$(printf 'snap_%03d.png' "$next")" >/dev/null || echo "Snapshot unavailable at $next" >&2
    echo "$mode $next"
    if ((next==1)); then next=30; else next=$((next+30)); fi
  fi
  sleep .5
done
rc=0
wait "$pid" || rc=$?
if [[ "$appid" = "$(view 2>/dev/null || true)" ]]; then
 aw key Pause >/dev/null
 sleep .3
 aw screenshot --output "$cwd/field.png" >/dev/null
fi
trap - EXIT
finish_game
tail -4 "$out/freefall.log" |cut -c1-160
tail -8 "$out/game.log" |cut -c1-150
exit "$rc"
