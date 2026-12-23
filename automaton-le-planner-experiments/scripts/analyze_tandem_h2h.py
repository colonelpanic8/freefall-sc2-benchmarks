#!/usr/bin/env python3
"""Parse a Tandem-vs-Tandem Automaton LE H2H match (replay + both planner traces)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import mpyq
from s2protocol import versions

FREEFALL_REPO = Path(os.environ.get("FREEFALL_REPO", Path.home() / "projects/freefall"))
PLANNER_TRACE_PY = FREEFALL_REPO / "scripts/planner-trace.py"


def parse_replay(replay_path: Path) -> dict:
    archive = mpyq.MPQArchive(str(replay_path))
    header = versions.latest().decode_replay_header(archive.header["user_data_header"]["content"])
    base_build = header["m_version"]["m_baseBuild"]
    proto = versions.build(base_build)
    details = proto.decode_replay_details(archive.read_file("replay.details"))
    game_events = list(proto.decode_replay_game_events(archive.read_file("replay.game.events")))
    tracker_events = list(proto.decode_replay_tracker_events(archive.read_file("replay.tracker.events")))

    players = {}
    for idx, p in enumerate(details["m_playerList"], start=1):
        name = p["m_name"].decode("utf-8", errors="replace")
        players[idx] = {
            "name": name,
            "result": p.get("m_result", 0),
            "orders": 0,
            "first_order_s": None,
            "stats": [],
            "trained": {},
            "buildings": {},
            "killed": {},
            "lost": {},
        }

    # Count SCmdEvents and first order time
    for ev in game_events:
        if ev.get("_event") == "NNet.Game.SCmdEvent":
            pid = ev.get("_userid", {}).get("m_userId", -1) + 1
            if pid in players:
                t = ev["_gameloop"] / 22.4
                players[pid]["orders"] += 1
                if players[pid]["first_order_s"] is None:
                    players[pid]["first_order_s"] = round(t, 2)

    units = {}
    max_loop = 0
    for ev in tracker_events:
        loop = ev.get("_gameloop", 0)
        if loop > max_loop:
            max_loop = loop
        t = round(loop / 22.4, 2)
        etype = ev.get("_event")
        if etype == "NNet.Replay.Tracker.SPlayerStatsEvent":
            pid = ev["m_playerId"]
            if pid in players:
                st = ev["m_stats"]
                players[pid]["stats"].append(
                    {
                        "t": t,
                        "workers": st.get("m_scoreValueWorkersActiveCount", 0),
                        "minerals": st.get("m_scoreValueMineralsCurrent", 0),
                        "vespene": st.get("m_scoreValueVespeneCurrent", 0),
                        "army_value": st.get("m_scoreValueMineralsUsedCurrentArmy", 0)
                        + st.get("m_scoreValueVespeneUsedCurrentArmy", 0),
                        "killed_value": st.get("m_scoreValueMineralsKilledArmy", 0)
                        + st.get("m_scoreValueVespeneKilledArmy", 0)
                        + st.get("m_scoreValueMineralsKilledEconomy", 0)
                        + st.get("m_scoreValueVespeneKilledEconomy", 0)
                        + st.get("m_scoreValueMineralsKilledTechnology", 0)
                        + st.get("m_scoreValueVespeneKilledTechnology", 0),
                        "lost_value": st.get("m_scoreValueMineralsLostArmy", 0)
                        + st.get("m_scoreValueVespeneLostArmy", 0)
                        + st.get("m_scoreValueMineralsLostEconomy", 0)
                        + st.get("m_scoreValueVespeneLostEconomy", 0)
                        + st.get("m_scoreValueMineralsLostTechnology", 0)
                        + st.get("m_scoreValueVespeneLostTechnology", 0),
                        "supply": st.get("m_scoreValueFoodUsed", 0) / 4096.0,
                        "cap": st.get("m_scoreValueFoodMade", 0) / 4096.0,
                    }
                )
        elif etype in ("NNet.Replay.Tracker.SUnitBornEvent", "NNet.Replay.Tracker.SUnitInitEvent"):
            tag = (ev["m_unitTagIndex"], ev["m_unitTagRecycle"])
            pid = ev["m_controlPlayerId"]
            utype = ev["m_unitTypeName"].decode("utf-8", errors="replace")
            units[tag] = (pid, utype)
            if loop > 0 and pid in players:
                bucket = "buildings" if etype.endswith("InitEvent") else "trained"
                players[pid][bucket][utype] = players[pid][bucket].get(utype, 0) + 1
        elif etype == "NNet.Replay.Tracker.SUnitDiedEvent":
            tag = (ev["m_unitTagIndex"], ev["m_unitTagRecycle"])
            info = units.pop(tag, None)
            if info:
                victim_pid, utype = info
                killer_pid = ev.get("m_killerPlayerId")
                if victim_pid in players:
                    players[victim_pid]["lost"][utype] = players[victim_pid]["lost"].get(utype, 0) + 1
                if killer_pid in players and killer_pid != victim_pid:
                    players[killer_pid]["killed"][utype] = players[killer_pid]["killed"].get(utype, 0) + 1

    return {
        "map": details["m_title"].decode("utf-8", errors="replace"),
        "duration_s": round(max_loop / 22.4, 2),
        "red": players[1],
        "blue": players[2],
    }


def planner_stats(trace_path: Path) -> dict:
    if not trace_path.exists():
        return {}
    out = subprocess.check_output(
        ["python3", str(PLANNER_TRACE_PY), "--stats", str(trace_path)],
        text=True,
    ).strip()
    lines = [l for l in out.splitlines() if l.strip()]
    return json.loads(lines[-1]) if lines else {}


def write_transcript(trace_path: Path, out_path: Path) -> None:
    if not trace_path.exists():
        return
    txt = subprocess.check_output(
        ["python3", str(PLANNER_TRACE_PY), "--reviews", str(trace_path)],
        text=True,
    )
    out_path.write_text(txt)


def main() -> int:
    run_dir = Path(sys.argv[1])
    data = parse_replay(run_dir / "match.SC2Replay")
    exp_path = run_dir / "experiment.json"
    if exp_path.exists():
        data["experiment"] = json.loads(exp_path.read_text())

    for side in ("red", "blue"):
        trace = run_dir / side / "trace.jsonl"
        data[side]["planner_stats"] = planner_stats(trace)
        write_transcript(trace, run_dir / side / "conversation.txt")

    (run_dir / "metrics.json").write_text(json.dumps(data, indent=2) + "\n")

    print(f"=== {run_dir.name} ({data['map']}, {data['duration_s']:.1f}s) ===")
    for side in ("red", "blue"):
        p = data[side]
        st = p["stats"][-1] if p["stats"] else {}
        ps = p["planner_stats"]
        res = {1: "VICTORY", 2: "DEFEAT"}.get(p["result"], "CUTOFF")
        print(
            f"{side.upper():4s} [{p['name']:18s}] {res:7s} | "
            f"sup={st.get('supply',0):5.0f}/{st.get('cap',0):<3.0f} scv={st.get('workers',0):2d} "
            f"army={st.get('army_value',0):5d} kill={st.get('killed_value',0):5d} lost={st.get('lost_value',0):5d} | "
            f"ord={p['orders']:3d} 1st={p['first_order_s']}s apm={ps.get('input_apm')} | "
            f"rev={ps.get('reviews')} p50={ps.get('review_p50_seconds')}s p90={ps.get('review_p90_seconds')}s "
            f"sent={ps.get('sent')} disc={ps.get('discarded_reviews')} ({ps.get('discarded_by_reason')}) "
            f"gap_p50={ps.get('median_dispatch_gap_seconds')}s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
