#!/usr/bin/env bash
# Sourced by both launchers from this directory.
match_briefing() {
  local mode=$1 out=$2 reference instructions
  local policy=${SC2_BRIEF_MODE:-planner}
  planner_args=()
  case "$policy" in
    planner)
      context=$(cat controls.txt)
      goal='Win the skirmish using the visible game window, mouse and keyboard. Continue until the match or session ends and report the result.'
      ;;
    shared)
      context="$(cat shared-controls.txt)

Pregame strategy brief (advisory, adjust to the screen):
$(sed '/^[*][*]Sources[*][*]/,$d' prepare.txt)"
      goal='Play StarCraft II as Terran to win the skirmish. Use the opening brief to develop an economy, train Marines, attack and reinforce. Adapt if attacked first. React to the live screen. Continue until the match or session ends. Use only the visible window, mouse and keyboard. No game API or external input scripts.'
      ;;
    *) echo "Use SC2_BRIEF_MODE=planner or shared" >&2; return 2;;
  esac
  printf '%s\n%s\n' "$context" "$goal" > "$out/task.txt"
  printf '%s\n' "$policy" > "$out/brief-mode.txt"
  case "$mode" in
    solo) planner_args=(--no-planner);;
    sol) return 0;;
    continuous|step)
      planner_args=(--planner --planner-mode "$mode" --planner-tools full --planner-interval 10)
      instructions=$(cat planner.txt)
      if [[ "$mode" == continuous ]]; then
        cp operator.txt "$out/operator-role.txt"
        context="$(cat operator.txt)

$context"
        instructions+="
Skydive already has the operator role and controls. For set_plan.text use only 'Red Terran. Follow my orders and handle the micro until the match ends.' Put current actions in the queue."
      fi
      if [[ "$policy" == planner ]]; then
        reference=$(sed '/^[*][*]Sources[*][*]/,$d' prepare.txt)
        [[ -n "$reference" ]] || return 1
        printf '%s\n' "$reference" > "$out/planner-brief.txt"
        planner_args+=(--planner-brief "$reference")
      fi
      printf '%s\n' "$instructions" > "$out/planner-instructions.txt"
      planner_args+=(--planner-instructions "$instructions")
      ;;
    *) return 2;;
  esac
}
