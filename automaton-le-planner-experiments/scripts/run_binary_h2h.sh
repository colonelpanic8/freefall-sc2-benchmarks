#!/usr/bin/env bash
set -euo pipefail
umask 077

BASE="${H2H_BASE:-$(cd "$(dirname "$0")/.." && pwd)}"
SUITE="$BASE/../automaton-le-h2h"
SC2_HOME="${SC2_HOME:-$HOME/.local/share/freefall/starcraft}"
FREEFALL_REPO="${FREEFALL_REPO:-$HOME/projects/freefall}"
FREEFALL_BIN="${FREEFALL_BIN:-$FREEFALL_REPO/target/release/freefall}"
MAP_FILE="${SC2_MAP_FILE:-Melee/AutomatonLE.SC2Map}"
SEED="${SC2_SEED:-90421}"
MAX_MINUTES="${SC2_MAX_MINUTES:-15}"
MAX_GAME_STEPS=$((MAX_MINUTES * 60 * 224 / 10))
FREEFALL_TIMEOUT=$((MAX_MINUTES * 60 + 90))

# Configurable Red (Player 1, host) and Blue (Player 2, join) Tandem setups
RED_LABEL="${RED_LABEL:-RedTandem}"
RED_MODE="${RED_MODE:-continuous}"
RED_MODEL="${RED_MODEL:-gpt-6.3-astra}"
RED_EFFORT="${RED_EFFORT:-low}"
RED_TIER="${RED_TIER:-default}"
RED_INTERVAL="${RED_INTERVAL:-10}"

BLUE_LABEL="${BLUE_LABEL:-BlueTandem}"
BLUE_MODE="${BLUE_MODE:-priorities}"
BLUE_MODEL="${BLUE_MODEL:-gpt-6.3-astra}"
BLUE_EFFORT="${BLUE_EFFORT:-low}"
BLUE_TIER="${BLUE_TIER:-default}"
BLUE_INTERVAL="${BLUE_INTERVAL:-10}"
RED_BIN="${RED_BIN:-$FREEFALL_BIN}"
BLUE_BIN="${BLUE_BIN:-$FREEFALL_BIN}"

BRIEF_FILE="${BRIEF_FILE:-astra_tandem_plan_v2.md}"
RUN_NAME="${1:-tandem-h2h-$(date -u +%Y%m%d-%H%M%S)}"
RUN_DIR="$BASE/$RUN_NAME"

mkdir -p "$RUN_DIR/sync" "$RUN_DIR/red" "$RUN_DIR/blue"
: > "$RUN_DIR/red/config.toml"
: > "$RUN_DIR/blue/config.toml"
sha256sum "$RED_BIN" "$BLUE_BIN" > "$RUN_DIR/binary.txt"
git -C "$FREEFALL_REPO" rev-parse HEAD > "$RUN_DIR/commit.txt"

cat > "$RUN_DIR/experiment.json" <<EOF
{
  "run": "$RUN_NAME",
  "map": "$MAP_FILE",
  "seed": $SEED,
  "max_minutes": $MAX_MINUTES,
  "brief": "$BRIEF_FILE",
  "red": {"label": "$RED_LABEL", "mode": "$RED_MODE", "model": "$RED_MODEL", "effort": "$RED_EFFORT", "tier": "$RED_TIER", "interval": $RED_INTERVAL, "bin": "$RED_BIN"},
  "blue": {"label": "$BLUE_LABEL", "mode": "$BLUE_MODE", "model": "$BLUE_MODEL", "effort": "$BLUE_EFFORT", "tier": "$BLUE_TIER", "interval": $BLUE_INTERVAL, "bin": "$BLUE_BIN"}
}
EOF

# Extract neutral strategy brief (replaces "Blue"/"Red" references with neutral "Your"/"Opponent")
python3 - "$SUITE/plans/$BRIEF_FILE" "$RUN_DIR/brief.txt" <<'PY'
import re, sys
from pathlib import Path

src = Path(sys.argv[1]).read_text()
m = re.search(r"(?ms)^##\s+TANDEM PLANNER BRIEF\s*\n(.*?)(?=^##\s+|\Z)", src)
if not m:
    raise SystemExit("Missing ## TANDEM PLANNER BRIEF")
brief = m.group(1).strip()
# Make color-neutral so Red and Blue receive identical strategic guidance
brief = re.sub(r"\bBlue\b", "Your", brief)
brief = re.sub(r"\bRed\b", "Enemy", brief)
Path(sys.argv[2]).write_text(brief + "\n")
print(f"Prepared color-neutral brief ({len(brief.split())} words)")
PY

CONTROLS_COMMON='StarCraft II 1v1 TvT on Automaton LE (standard 2-player ladder map: main base with ramp down to natural expansion, multiple expansions). Use only the visible game window, mouse and keyboard. No scripts or game API. Leave speed, fog and Pause alone. Avoid F4-F12. Continue until Victory, Defeat, or session end.

HUD & controls (PySC2 viewer): Top-left shows Minerals, Vespene, Food, and live available hotkeys for whatever is selected. Selection is at top-right. Minimap is at bottom-left (green marks your starting base; red circle marks the opponent starting main base — spawns can be either bottom-left or top-right, so always read the minimap!). Left-click selects; drag-box selects multiple units; right-click moves/gathers. Press hotkeys one key at a time. Press `[` (left bracket) to select idle workers (`Ctrl+[` selects all idle workers) and `]` (right bracket) to select your entire army (do NOT use F1/F2). Ctrl+1..9 assigns and 1..9 recalls control groups. Common Terran hotkeys: CC -> S (SCV); SCV Basic build B then S (Supply Depot), B (Barracks), R (Refinery), U (Bunker), C (Command Center), E (Engineering Bay); SCV Advanced build V then F (Factory), S (Starport), A (Armory); Barracks -> A (Marine), D (Marauder), R (Reaper), X (Tech Lab), C (Reactor); Factory -> S (Siege Tank), E (Hellion), X (Tech Lab), C (Reactor); Starport -> D (Medivac), V (Viking), E (Banshee); Units -> A then left-click to attack-move. Left-click minimap moves camera; right-click or A+left-click minimap sends units. Check top-left HUD for exact hotkeys whenever unsure.'

build_prompts() {
  local side_dir=$1 my_color=$2 opp_color=$3 mode=$4
  local op_role planner_instr

  if [[ "$mode" == "priorities" ]]; then
    op_role="You are playing StarCraft II 1v1 TvT on Automaton LE as **${my_color} Terran** against **${opp_color} Terran** (green = your base on minimap; red circle = ${opp_color}'s starting main base). Your parent planner owns high-level strategy and sets ordered standing priorities that you loop continuously without ever waiting for orders. You own all execution, macro rhythm, hotkeys, placement, camera, and tactical micro. When an OVERRIDE NOW arrives, execute it immediately and resume standing priorities. Report only major sightings, enemy tech, urgent threats, blockers, or Victory/Defeat with [To Planner] (avoid routine narration)."
    planner_instr="You are the live strategic parent directing Skydive (${my_color} Terran) in a real-time 1v1 TvT match on Automaton LE against a live ${opp_color} Terran opponent. Always check the minimap for which corner is yours (green) vs ${opp_color}'s main (red circle).
You own high-level strategy, build composition, tech switches, expansion timing, scouting, and attack/retreat posture. Skydive owns all execution, hotkeys, placement, camera, and micro. Your pre-game brief is advisory — pivot immediately when scouting or screen evidence demands it.
NEVER call ask_user. NEVER call finish_task unless the match visibly shows Victory or Defeat.
Start with set_priorities: give 4-6 crisp, durable standing priorities (highest first) covering survival/defense, continuous SCVs & supply, core production, expansion/tech, and current strategic posture.
Default to wait_for_update (with empty memory \"\" when notes haven't changed) whenever Skydive is active and current priorities fit. Use update_priorities only when phase, tech mix, expansion, or posture should materially change. Use override_now sparingly for urgent one-shot interrupts (e.g. scan enemy main now, defend raid now, pull back immediately). Remind Skydive of '[' (idle workers) and ']' (all army) where helpful. Never forward raw brief text."
  else
    op_role="You are playing StarCraft II 1v1 TvT on Automaton LE as **${my_color} Terran** against **${opp_color} Terran** (green = your base on minimap; red circle = ${opp_color}'s starting main base). Your parent planner owns high-level strategy and sends you short-term orders, sometimes several at once. Handle the micro, selection, production rhythm, and emergency tactical retreats/defense efficiently. Keep executing continuously without idling, and report enemy sightings, army counts, threats, or blockers with [To Planner]."
    planner_instr="You are the live strategic parent directing Skydive (${my_color} Terran) in a real-time 1v1 TvT match on Automaton LE against a live ${opp_color} Terran opponent. Always check the minimap for which corner is yours (green) vs ${opp_color}'s main (red circle).
You own the build order, spending, scouting, tech choices, timings, attack/retreat decisions, and mid-game adaptation. Your pre-game brief is advisory — deviate immediately whenever screen evidence or reports show something unexpected.
NEVER call ask_user. NEVER call finish_task unless the match visibly shows Victory or Defeat. Always keep an active continuous plan and concrete queue running!
ALWAYS use update_queue (not message_skydive) whenever you want Skydive to take action! Pass empty memory \"\" when your strategic notes haven't changed to stay fast.
Keep Skydive's APM high: put 2-4 concrete, immediately actionable orders in the queue at a time (remind Skydive of '[' for idle workers and ']' to select all army) so Skydive never sits idle. Never forward raw brief text."
  fi

  printf '%s\n\n%s\n' "$op_role" "$CONTROLS_COMMON" > "$side_dir/context.txt"
  printf 'Win this 1v1 TvT StarCraft II match on Automaton LE as %s Terran against %s Terran. Continue until Victory, Defeat, or session end and report the visible result.\n' "$my_color" "$opp_color" > "$side_dir/goal.txt"
  printf '%s\n' "$planner_instr" > "$side_dir/planner-instructions.txt"
}

build_prompts "$RUN_DIR/red" "Red" "Blue" "$RED_MODE"
build_prompts "$RUN_DIR/blue" "Blue" "Red" "$BLUE_MODE"

WS_RED="th2h-red-$$"
WS_BLUE="th2h-blue-$$"
agent-workspace-linux workspace start --ack-hidden-workspace --id "$WS_RED" --width 1280 --height 720 --purpose "SC2 Tandem H2H Red ($RED_LABEL)" >/dev/null
agent-workspace-linux workspace start --ack-hidden-workspace --id "$WS_BLUE" --width 1280 --height 720 --purpose "SC2 Tandem H2H Blue ($BLUE_LABEL)" >/dev/null

FF_RED_PID=""
FF_BLUE_PID=""
SC2_RED_PID=""
SC2_BLUE_PID=""

cleanup() {
  touch "$RUN_DIR/sync/stop.flag" 2>/dev/null || true
  for p in "$FF_RED_PID" "$FF_BLUE_PID"; do
    [[ -n "$p" ]] && kill -INT "$p" 2>/dev/null || true
  done
  sleep 2
  for p in "$FF_RED_PID" "$FF_BLUE_PID"; do
    [[ -n "$p" ]] && kill -TERM "$p" 2>/dev/null || true
  done
  for p in "$SC2_RED_PID" "$SC2_BLUE_PID"; do
    [[ -n "$p" ]] && wait "$p" 2>/dev/null || true
  done
  agent-workspace-linux workspace stop --id "$WS_RED" >/dev/null 2>&1 || true
  agent-workspace-linux workspace stop --id "$WS_BLUE" >/dev/null 2>&1 || true
}
trap cleanup EXIT

RED_INFO=$(agent-workspace-linux workspace status --id "$WS_RED")
RED_DISP=$(jq -r .display <<< "$RED_INFO")
RED_XAUTH=$(jq -r .xauthority_path <<< "$RED_INFO")

BLUE_INFO=$(agent-workspace-linux workspace status --id "$WS_BLUE")
BLUE_DISP=$(jq -r .display <<< "$BLUE_INFO")
BLUE_XAUTH=$(jq -r .xauthority_path <<< "$BLUE_INFO")

PORTS=$(python3 -c '
import socket
socks, ports = [], []
for _ in range(4):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    ports.append(str(s.getsockname()[1]))
    socks.append(s)
for s in socks: s.close()
print(",".join(ports))
')
echo "[TH2H] Run=$RUN_DIR Map=$MAP_FILE Seed=$SEED MaxMin=$MAX_MINUTES"
echo "[TH2H] Red=$RED_LABEL ($RED_MODE, $RED_MODEL, effort=$RED_EFFORT, tier=$RED_TIER, int=${RED_INTERVAL}s)"
echo "[TH2H] Blue=$BLUE_LABEL ($BLUE_MODE, $BLUE_MODEL, effort=$BLUE_EFFORT, tier=$BLUE_TIER, int=${BLUE_INTERVAL}s)"

launch_sc2() {
  local disp=$1 xauth=$2 role=$3 name=$4 replay=$5 log=$6
  env \
    SC2_HOME="$SC2_HOME" \
    SC2PATH="$SC2_HOME/data" \
    PYGAME_HIDE_SUPPORT_PROMPT=1 \
    SDL_FRAMEBUFFER_ACCELERATION=0 SDL_RENDER_DRIVER=software \
    SDL_VIDEO_WINDOW_POS=0,0 SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy \
    EGL_PLATFORM=surfaceless \
    LD_LIBRARY_PATH="$SC2_HOME/gl/lib:/run/opengl-driver/lib:${LD_LIBRARY_PATH:-}" \
    __EGL_VENDOR_LIBRARY_DIRS=/run/opengl-driver/share/glvnd/egl_vendor.d \
    DISPLAY="$disp" XAUTHORITY="$xauth" \
    "$SC2_HOME/.venv/bin/python" -u "$SUITE/scripts/start_mp.py" \
      --role "$role" --map-file "$MAP_FILE" \
      --player-name "$name" --race terran --seed "$SEED" \
      --ports "$PORTS" --sync-dir "$RUN_DIR/sync" \
      --replay-out "$replay" --fps 11.2 --step-mul 2 --max-game-steps "$MAX_GAME_STEPS" \
      > "$log" 2>&1 &
  echo $!
}

SC2_RED_PID=$(launch_sc2 "$RED_DISP" "$RED_XAUTH" host "$RED_LABEL" "$RUN_DIR/match.SC2Replay" "$RUN_DIR/red/game.log")
SC2_BLUE_PID=$(launch_sc2 "$BLUE_DISP" "$BLUE_XAUTH" join "$BLUE_LABEL" "" "$RUN_DIR/blue/game.log")

echo "[TH2H] Waiting for both SC2 viewers to render frame 0..."
for _ in $(seq 1 180); do
  if [[ -f "$RUN_DIR/sync/ready_host.flag" && -f "$RUN_DIR/sync/ready_join.flag" ]]; then
    break
  fi
  sleep 0.5
done
[[ -f "$RUN_DIR/sync/ready_host.flag" && -f "$RUN_DIR/sync/ready_join.flag" ]] || {
  echo "[TH2H] SC2 failed to initialize!"
  tail -n 20 "$RUN_DIR/red/game.log" "$RUN_DIR/blue/game.log"
  exit 1
}

launch_freefall() {
  local disp=$1 xauth=$2 side_dir=$3 mode=$4 model=$5 effort=$6 tier=$7 interval=$8 bin=$9
  local -a extra=()
  if [[ "$tier" != "default" ]]; then
    extra+=(--planner-service-tier "$tier")
  fi
  DISPLAY="$disp" XAUTHORITY="$xauth" XDG_SESSION_TYPE=x11 YDOTOOL_SOCKET="$side_dir/disabled-ydotool" \
    env -u WAYLAND_DISPLAY -u SWAYSOCK -u HYPRLAND_INSTANCE_SIGNATURE -u NIRI_SOCKET \
    stdbuf -oL -eL "$bin" \
      --mode linux --no-mic --no-wake-word --no-hyprland-bindings \
      --planner --planner-mode "$mode" --planner-tools limited \
      --planner-model "$model" --planner-reasoning-effort "$effort" \
      --planner-interval "$interval" \
      "${extra[@]}" \
      --planner-brief "$(cat "$RUN_DIR/brief.txt")" \
      --planner-instructions "$(cat "$side_dir/planner-instructions.txt")" \
      --fps 10 --reasoning-effort none \
      --session-config "$side_dir/config.toml" \
      --timeout "$FREEFALL_TIMEOUT" \
      --trace "$side_dir/trace.jsonl" \
      --context "$(cat "$side_dir/context.txt")" \
      --prompt "$(cat "$side_dir/goal.txt")" \
      > "$side_dir/freefall.log" 2>&1 &
  echo $!
}

FF_RED_PID=$(launch_freefall "$RED_DISP" "$RED_XAUTH" "$RUN_DIR/red" "$RED_MODE" "$RED_MODEL" "$RED_EFFORT" "$RED_TIER" "$RED_INTERVAL" "$RED_BIN")
FF_BLUE_PID=$(launch_freefall "$BLUE_DISP" "$BLUE_XAUTH" "$RUN_DIR/blue" "$BLUE_MODE" "$BLUE_MODEL" "$BLUE_EFFORT" "$BLUE_TIER" "$BLUE_INTERVAL" "$BLUE_BIN")

for _ in $(seq 1 120); do
  if grep -q "session.created" "$RUN_DIR/red/freefall.log" 2>/dev/null \
     && grep -q "session.created" "$RUN_DIR/blue/freefall.log" 2>/dev/null; then
    break
  fi
  if ! kill -0 "$FF_RED_PID" 2>/dev/null || ! kill -0 "$FF_BLUE_PID" 2>/dev/null; then
    echo "[TH2H] One Freefall process exited before session.created!"
    tail -n 20 "$RUN_DIR/red/freefall.log" "$RUN_DIR/blue/freefall.log"
    exit 1
  fi
  sleep 0.25
done

echo "[TH2H] BOTH Tandem sessions connected! Starting match at $(date -Iseconds)!"
touch "$RUN_DIR/sync/go.flag"
START_TS=$(date +%s)
NEXT_SNAP=60

while kill -0 "$SC2_RED_PID" 2>/dev/null && kill -0 "$SC2_BLUE_PID" 2>/dev/null; do
  if ! kill -0 "$FF_RED_PID" 2>/dev/null && ! kill -0 "$FF_BLUE_PID" 2>/dev/null; then
    echo "[TH2H] Both Freefall controllers exited."
    break
  fi
  NOW=$(date +%s)
  ELAPSED=$((NOW - START_TS))
  if (( ELAPSED >= NEXT_SNAP )); then
    TAG=$(printf "%03d" "$NEXT_SNAP")
    timeout 6s agent-workspace-linux workspace screenshot --id "$WS_RED" --output "$RUN_DIR/red/snap_${TAG}.png" >/dev/null 2>&1 || true
    timeout 6s agent-workspace-linux workspace screenshot --id "$WS_BLUE" --output "$RUN_DIR/blue/snap_${TAG}.png" >/dev/null 2>&1 || true
    echo "[TH2H] t=${ELAPSED}s snapshots captured (${TAG})"
    NEXT_SNAP=$((NEXT_SNAP + 60))
  fi
  sleep 1
done

echo "[TH2H] Match loop ended at $(date -Iseconds)! Saving replay..."
timeout 6s agent-workspace-linux workspace screenshot --id "$WS_RED" --output "$RUN_DIR/red/final.png" >/dev/null 2>&1 || true
timeout 6s agent-workspace-linux workspace screenshot --id "$WS_BLUE" --output "$RUN_DIR/blue/final.png" >/dev/null 2>&1 || true
touch "$RUN_DIR/sync/stop.flag"
kill -INT "$FF_RED_PID" "$FF_BLUE_PID" 2>/dev/null || true
wait "$SC2_RED_PID" "$SC2_BLUE_PID" 2>/dev/null || true
wait "$FF_RED_PID" "$FF_BLUE_PID" 2>/dev/null || true

grep -E 'MATCH_END|MAX_STEPS|Wrote replay|EXIT' "$RUN_DIR/red/game.log" "$RUN_DIR/blue/game.log" || true
ls -la "$RUN_DIR/match.SC2Replay" 2>/dev/null || true
echo "[TH2H] Done! Output dir: $RUN_DIR"
