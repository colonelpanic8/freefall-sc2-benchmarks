#!/usr/bin/env bash
set -euo pipefail
umask 077

BASE="${H2H_BASE:-$(cd "$(dirname "$0")/.." && pwd)}"
SC2_HOME="${SC2_HOME:-$HOME/.local/share/freefall/starcraft}"
FREEFALL_REPO="${FREEFALL_REPO:-$HOME/projects/freefall}"
FREEFALL_BIN="${FREEFALL_BIN:-$FREEFALL_REPO/target/release/freefall}"
MAP_FILE="${SC2_MAP_FILE:-Melee/AutomatonLE.SC2Map}"
SEED="${SC2_SEED:-90421}"
SOLO_PLAN_FILE="${SOLO_PLAN_FILE:-plans/fable_solo_plan_v3.md}"
TANDEM_PLAN_FILE="${TANDEM_PLAN_FILE:-plans/astra_tandem_plan_v2.md}"
MAX_MINUTES="${SC2_MAX_MINUTES:-15}"
MAX_GAME_STEPS=$((MAX_MINUTES * 60 * 224 / 10))
FREEFALL_TIMEOUT=$((MAX_MINUTES * 60 + 90))
RUN_NAME="${1:-match-$(date -u +%Y%m%d-%H%M%S)}"
RUN_DIR="$BASE/$RUN_NAME"

mkdir -p "$RUN_DIR/sync" "$RUN_DIR/solo" "$RUN_DIR/tandem"
: > "$RUN_DIR/solo/config.toml"
: > "$RUN_DIR/tandem/config.toml"
sha256sum "$FREEFALL_BIN" > "$RUN_DIR/binary.txt"
git -C "$FREEFALL_REPO" rev-parse HEAD > "$RUN_DIR/commit.txt" 2>/dev/null || echo "unknown" > "$RUN_DIR/commit.txt"

# Extract only the playable sections (exclude ## RATIONALE)
python3 - "$BASE" "$RUN_DIR" "$SOLO_PLAN_FILE" "$TANDEM_PLAN_FILE" <<'PY'
import re, sys
from pathlib import Path

base, run = Path(sys.argv[1]), Path(sys.argv[2])
solo_file, tandem_file = sys.argv[3], sys.argv[4]

def extract_section(text: str, heading: str) -> str:
    m = re.search(rf"(?ms)^##\s+{re.escape(heading)}\s*\n(.*?)(?=^##\s+|\Z)", text)
    if not m:
        raise SystemExit(f"Missing section ## {heading}")
    return m.group(1).strip()

solo_plan = extract_section((base / solo_file).read_text(), "SOLO GAME PLAN")
tandem_brief = extract_section((base / tandem_file).read_text(), "TANDEM PLANNER BRIEF")
(run / "solo/plan.txt").write_text(solo_plan + "\n")
(run / "tandem/planner-brief.txt").write_text(tandem_brief + "\n")
print(f"Extracted solo plan from {solo_file} ({len(solo_plan.split())} words / {len(solo_plan)} chars) and tandem brief from {tandem_file} ({len(tandem_brief.split())} words / {len(tandem_brief)} chars)")
PY

CONTROLS_COMMON='StarCraft II 1v1 TvT on Automaton LE (standard 2-player ladder map: main base with ramp down to natural expansion, multiple expansions). Use only the visible game window, mouse and keyboard. No scripts or game API. Leave speed, fog and Pause alone. Avoid F4-F12. Continue until Victory, Defeat, or session end.

HUD & controls (PySC2 viewer): Top-left shows Minerals, Vespene, Food, and live available hotkeys for whatever is selected. Selection is at top-right. Minimap is at bottom-left (green marks your starting base; red circle marks the opponent starting main base — spawns can be either bottom-left or top-right, so always read the minimap!). Left-click selects; drag-box selects multiple units; right-click moves/gathers. Press hotkeys one key at a time. Press `[` (left bracket) to select idle workers (`Ctrl+[` selects all idle workers) and `]` (right bracket) to select your entire army (do NOT use F1/F2). Ctrl+1..9 assigns and 1..9 recalls control groups. Common Terran hotkeys: CC -> S (SCV); SCV Basic build B then S (Supply Depot), B (Barracks), R (Refinery), U (Bunker), C (Command Center), E (Engineering Bay); SCV Advanced build V then F (Factory), S (Starport), A (Armory); Barracks -> A (Marine), D (Marauder), R (Reaper), X (Tech Lab), C (Reactor); Factory -> S (Siege Tank), E (Hellion), X (Tech Lab), C (Reactor); Starport -> D (Medivac), V (Viking), E (Banshee); Units -> A then left-click to attack-move. Left-click minimap moves camera; right-click or A+left-click minimap sends units. Check top-left HUD for exact hotkeys whenever unsure.'

SOLO_CONTEXT="You control **Red Terran** against a live **Blue Terran** opponent (green = your base on minimap; red circle = Blue's starting main base).

$CONTROLS_COMMON

Pre-game strategy plan (advisory — follow its core plan, stay flexible, and adapt to what you actually see on screen):
$(cat "$RUN_DIR/solo/plan.txt")"

SOLO_GOAL="Win this 1v1 TvT StarCraft II match on Automaton LE as Red Terran against Blue Terran. Execute your pre-game plan decisively while staying flexible: react immediately to enemy attacks, scouting info, or stalled pushes, keep workers/supply/production active, and play continuously until Victory, Defeat, or session end."

TANDEM_OPERATOR="You are playing StarCraft II 1v1 TvT on Automaton LE as **Blue Terran** against **Red Terran** (green = your base on minimap; red circle = Red's starting main base). Your parent planner owns high-level strategy and sends you short-term orders, sometimes several at once. Handle the micro, selection, production rhythm, and emergency tactical retreats/defense efficiently. Keep executing continuously without idling, and report enemy sightings, army counts, losses, or blockers with [To Planner]."

TANDEM_CONTEXT="$TANDEM_OPERATOR

$CONTROLS_COMMON"

TANDEM_GOAL="Win this 1v1 TvT StarCraft II match on Automaton LE as Blue Terran against Red Terran. Continue until Victory, Defeat, or session end and report the visible result."

TANDEM_PLANNER_INSTR="You are the live strategic parent directing Skydive (Blue Terran) in a real-time 1v1 TvT match on Automaton LE against Solo Skydive (Red Terran). Always check the minimap for which corner is yours (green) vs Red's main (red circle) — spawns can be either bottom-left or top-right.
You own the build order, spending, scouting, tech choices, timings, attack/retreat decisions, and mid-game adaptation. Your pre-game brief is advisory — deviate immediately whenever screen evidence or reports show something unexpected.
NEVER call ask_user. NEVER call finish_task unless the match visibly shows Victory or Defeat. Always keep an active continuous plan and concrete queue running!
ALWAYS use update_queue (not message_skydive) whenever you want Skydive to take action! Only use message_skydive for pure clarifications that require no new work.
Keep Skydive's APM high: put 2-4 concrete, immediately actionable orders in the queue at a time (remind Skydive it can press '[' for idle workers and ']' to select all army!) so Skydive never sits idle. For set_plan.text use a concise standing rule like: 'Blue Terran. Execute queued orders, keep SCVs/supply/production active, handle micro and urgent defense continuously, and report enemy contact or blockers.' Never forward the raw brief text to Skydive."

printf '%s\n' "$SOLO_CONTEXT" > "$RUN_DIR/solo/context.txt"
printf '%s\n' "$SOLO_GOAL" > "$RUN_DIR/solo/goal.txt"
printf '%s\n' "$TANDEM_CONTEXT" > "$RUN_DIR/tandem/context.txt"
printf '%s\n' "$TANDEM_GOAL" > "$RUN_DIR/tandem/goal.txt"
printf '%s\n' "$TANDEM_PLANNER_INSTR" > "$RUN_DIR/tandem/planner-instructions.txt"

WS_SOLO="h2h-solo-$$"
WS_TANDEM="h2h-tandem-$$"
agent-workspace-linux workspace start --ack-hidden-workspace --id "$WS_SOLO" --width 1280 --height 720 --purpose "SC2 H2H Solo Skydive" >/dev/null
agent-workspace-linux workspace start --ack-hidden-workspace --id "$WS_TANDEM" --width 1280 --height 720 --purpose "SC2 H2H Tandem Astra+Skydive" >/dev/null

FF_SOLO_PID=""
FF_TANDEM_PID=""
SC2_SOLO_PID=""
SC2_TANDEM_PID=""

cleanup() {
  touch "$RUN_DIR/sync/stop.flag" 2>/dev/null || true
  for p in "$FF_SOLO_PID" "$FF_TANDEM_PID"; do
    [[ -n "$p" ]] && kill -INT "$p" 2>/dev/null || true
  done
  sleep 2
  for p in "$FF_SOLO_PID" "$FF_TANDEM_PID"; do
    [[ -n "$p" ]] && kill -TERM "$p" 2>/dev/null || true
  done
  for p in "$SC2_SOLO_PID" "$SC2_TANDEM_PID"; do
    [[ -n "$p" ]] && wait "$p" 2>/dev/null || true
  done
  agent-workspace-linux workspace stop --id "$WS_SOLO" >/dev/null 2>&1 || true
  agent-workspace-linux workspace stop --id "$WS_TANDEM" >/dev/null 2>&1 || true
}
trap cleanup EXIT

SOLO_INFO=$(agent-workspace-linux workspace status --id "$WS_SOLO")
SOLO_DISP=$(jq -r .display <<< "$SOLO_INFO")
SOLO_XAUTH=$(jq -r .xauthority_path <<< "$SOLO_INFO")

TANDEM_INFO=$(agent-workspace-linux workspace status --id "$WS_TANDEM")
TANDEM_DISP=$(jq -r .display <<< "$TANDEM_INFO")
TANDEM_XAUTH=$(jq -r .xauthority_path <<< "$TANDEM_INFO")

# Pick 4 fresh ports
PORTS=$(python3 -c '
import socket
socks = []
ports = []
for _ in range(4):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    ports.append(str(s.getsockname()[1]))
    socks.append(s)
for s in socks: s.close()
print(",".join(ports))
')
echo "[H2H] Run=$RUN_DIR Map=$MAP_FILE Seed=$SEED MaxMin=$MAX_MINUTES Ports=$PORTS"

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
    "$SC2_HOME/.venv/bin/python" -u "$BASE/scripts/start_mp.py" \
    --role "$role" --map-file "$MAP_FILE" \
    --player-name "$name" --race terran --seed "$SEED" \
    --ports "$PORTS" --sync-dir "$RUN_DIR/sync" \
    --replay-out "$replay" --fps 11.2 --step-mul 2 --max-game-steps "$MAX_GAME_STEPS" \
    > "$log" 2>&1 &
  echo $!
}

SC2_SOLO_PID=$(launch_sc2 "$SOLO_DISP" "$SOLO_XAUTH" host SoloSkydive "$RUN_DIR/match.SC2Replay" "$RUN_DIR/solo/game.log")
SC2_TANDEM_PID=$(launch_sc2 "$TANDEM_DISP" "$TANDEM_XAUTH" join TandemAstra "" "$RUN_DIR/tandem/game.log")

echo "[H2H] Waiting for both SC2 viewers to render frame 0..."
for _ in $(seq 1 180); do
  if [[ -f "$RUN_DIR/sync/ready_host.flag" && -f "$RUN_DIR/sync/ready_join.flag" ]]; then
    break
  fi
  sleep 0.5
done
[[ -f "$RUN_DIR/sync/ready_host.flag" && -f "$RUN_DIR/sync/ready_join.flag" ]] || {
  echo "[H2H] SC2 failed to initialize!"
  tail -n 20 "$RUN_DIR/solo/game.log" "$RUN_DIR/tandem/game.log"
  exit 1
}

agent-workspace-linux workspace screenshot --id "$WS_SOLO" --output "$RUN_DIR/solo/start.png" >/dev/null
agent-workspace-linux workspace screenshot --id "$WS_TANDEM" --output "$RUN_DIR/tandem/start.png" >/dev/null
echo "[H2H] Both SC2 windows ready at frame 0. Connecting both Freefall sessions..."

# Launch Solo Skydive
DISPLAY="$SOLO_DISP" XAUTHORITY="$SOLO_XAUTH" XDG_SESSION_TYPE=x11 YDOTOOL_SOCKET="$RUN_DIR/disabled-solo-ydotool" \
  env -u WAYLAND_DISPLAY -u SWAYSOCK -u HYPRLAND_INSTANCE_SIGNATURE -u NIRI_SOCKET \
  stdbuf -oL -eL "$FREEFALL_BIN" \
    --mode linux --no-mic --no-wake-word --no-hyprland-bindings --no-planner \
    --fps 10 --reasoning-effort none \
    --session-config "$RUN_DIR/solo/config.toml" \
    --timeout "$FREEFALL_TIMEOUT" \
    --trace "$RUN_DIR/solo/trace.jsonl" \
    --context "$SOLO_CONTEXT" \
    --prompt "$SOLO_GOAL" \
    > "$RUN_DIR/solo/freefall.log" 2>&1 &
FF_SOLO_PID=$!

# Launch Tandem (Astra continuous planner + Skydive operator)
DISPLAY="$TANDEM_DISP" XAUTHORITY="$TANDEM_XAUTH" XDG_SESSION_TYPE=x11 YDOTOOL_SOCKET="$RUN_DIR/disabled-tandem-ydotool" \
  env -u WAYLAND_DISPLAY -u SWAYSOCK -u HYPRLAND_INSTANCE_SIGNATURE -u NIRI_SOCKET \
  stdbuf -oL -eL "$FREEFALL_BIN" \
    --mode linux --no-mic --no-wake-word --no-hyprland-bindings \
    --planner --planner-mode continuous --planner-tools limited --planner-interval 10 \
    --planner-brief "$(cat "$RUN_DIR/tandem/planner-brief.txt")" \
    --planner-instructions "$TANDEM_PLANNER_INSTR" \
    --fps 10 --reasoning-effort none \
    --session-config "$RUN_DIR/tandem/config.toml" \
    --timeout "$FREEFALL_TIMEOUT" \
    --trace "$RUN_DIR/tandem/trace.jsonl" \
    --context "$TANDEM_CONTEXT" \
    --prompt "$TANDEM_GOAL" \
    > "$RUN_DIR/tandem/freefall.log" 2>&1 &
FF_TANDEM_PID=$!

# Wait for BOTH Skydive sessions to emit session.created before unfreezing frame 0
for _ in $(seq 1 120); do
  if grep -q "session.created" "$RUN_DIR/solo/freefall.log" 2>/dev/null \
     && grep -q "session.created" "$RUN_DIR/tandem/freefall.log" 2>/dev/null; then
    break
  fi
  if ! kill -0 "$FF_SOLO_PID" 2>/dev/null || ! kill -0 "$FF_TANDEM_PID" 2>/dev/null; then
    echo "[H2H] One Freefall process exited before session.created!"
    tail -n 20 "$RUN_DIR/solo/freefall.log" "$RUN_DIR/tandem/freefall.log"
    exit 1
  fi
  sleep 0.25
done

echo "[H2H] BOTH Skydive sessions connected! Starting match at $(date -Iseconds)!"
touch "$RUN_DIR/sync/go.flag"
START_TS=$(date +%s)
NEXT_SNAP=30

while kill -0 "$SC2_SOLO_PID" 2>/dev/null && kill -0 "$SC2_TANDEM_PID" 2>/dev/null; do
  if ! kill -0 "$FF_SOLO_PID" 2>/dev/null && ! kill -0 "$FF_TANDEM_PID" 2>/dev/null; then
    echo "[H2H] Both Freefall controllers exited."
    break
  fi
  NOW=$(date +%s)
  ELAPSED=$((NOW - START_TS))
  if (( ELAPSED >= NEXT_SNAP )); then
    TAG=$(printf "%03d" "$NEXT_SNAP")
    timeout 6s agent-workspace-linux workspace screenshot --id "$WS_SOLO" --output "$RUN_DIR/solo/snap_${TAG}.png" >/dev/null 2>&1 || true
    timeout 6s agent-workspace-linux workspace screenshot --id "$WS_TANDEM" --output "$RUN_DIR/tandem/snap_${TAG}.png" >/dev/null 2>&1 || true
    echo "[H2H] t=${ELAPSED}s snapshots captured (${TAG})"
    NEXT_SNAP=$((NEXT_SNAP + 30))
  fi
  sleep 1
done

echo "[H2H] Match loop ended at $(date -Iseconds)! Capturing final snapshots and saving replay..."
timeout 6s agent-workspace-linux workspace screenshot --id "$WS_SOLO" --output "$RUN_DIR/solo/final.png" >/dev/null 2>&1 || true
timeout 6s agent-workspace-linux workspace screenshot --id "$WS_TANDEM" --output "$RUN_DIR/tandem/final.png" >/dev/null 2>&1 || true
touch "$RUN_DIR/sync/stop.flag"
kill -INT "$FF_SOLO_PID" "$FF_TANDEM_PID" 2>/dev/null || true
wait "$SC2_SOLO_PID" "$SC2_TANDEM_PID" 2>/dev/null || true
wait "$FF_SOLO_PID" "$FF_TANDEM_PID" 2>/dev/null || true

echo "[H2H] === GAME LOG TAILS ==="
grep -E 'MATCH_END|MAX_STEPS|Wrote replay|EXIT' "$RUN_DIR/solo/game.log" "$RUN_DIR/tandem/game.log" || true
ls -la "$RUN_DIR/match.SC2Replay" 2>/dev/null || true
echo "[H2H] Done! Output dir: $RUN_DIR"
