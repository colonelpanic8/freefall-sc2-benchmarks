#!/usr/bin/env python3
"""Analyze a head-to-head Solo Skydive vs Tandem (Astra + Skydive) StarCraft II match."""
import json
import sys
from collections import Counter
from pathlib import Path

from mpyq import MPQArchive
from s2protocol import versions

FPS = 22.4


def parse_trace(path: Path):
    cmds = Counter()
    batches = 0
    t0 = None
    t1 = None
    planner_events = []
    start_ts = None
    if not path.is_file():
        return {}
    for line in path.read_text().splitlines():
        rec = json.loads(line)
        ts = rec.get("ts")
        if start_ts is None and ts is not None:
            start_ts = ts
        ev = rec.get("event", {})
        d = rec.get("dir")
        if ev.get("type") == "computer.commands":
            batches += 1
            if t0 is None:
                t0 = ts
            t1 = ts
            for u in ev.get("updates", []):
                if u.get("op") == "ready":
                    cmd = u.get("command", {})
                    kind = cmd.get("type", "unknown")
                    cmds[kind] += 1
                    if kind == "computer.ink" and cmd.get("text"):
                        planner_events.append((ts - start_ts, "CHILD->PARENT", cmd["text"]))
        elif d == "ui" and isinstance(ev.get("message"), str) and ev["message"].startswith("[PLANNER]"):
            planner_events.append((ts - start_ts, "PARENT", ev["message"]))
        elif d == "out" and ev.get("type") == "input.text.append" and str(ev.get("text", "")).startswith("[Planner]"):
            planner_events.append((ts - start_ts, "WIRE_TO_CHILD", ev["text"]))
    span = (t1 - t0) if (t0 is not None and t1 is not None and t1 > t0) else 0.0
    actions = cmds["computer.click"] + cmds["computer.drag"] + cmds["computer.press"] + cmds["computer.hold"]
    return {
        "batches": batches,
        "actions": actions,
        "active_span_s": round(span, 1),
        "input_apm": round(actions / (span / 60.0), 1) if span > 1 else 0.0,
        "breakdown": dict(cmds),
        "planner_events": planner_events,
    }


def parse_replay(replay_path: Path):
    a = MPQArchive(str(replay_path))
    h = versions.latest().decode_replay_header(a.header["user_data_header"]["content"])
    proto = versions.build(h["m_version"]["m_baseBuild"])
    detail = proto.decode_replay_details(a.read_file("replay.details"))
    tracker = list(proto.decode_replay_tracker_events(a.read_file("replay.tracker.events")))
    game_ev = list(proto.decode_replay_game_events(a.read_file("replay.game.events")))

    res_map = {0: "Unfinished", 1: "Victory", 2: "Defeat", 3: "Tie"}
    players = {}
    for idx, pl in enumerate(detail["m_playerList"], start=1):
        players[idx] = {
            "name": pl["m_name"].decode(),
            "race": pl["m_race"].decode(),
            "result": res_map.get(pl["m_result"], "Unknown"),
            "trained": Counter(),
            "buildings_done": Counter(),
            "killed": Counter(),
            "lost": Counter(),
            "stats": [],
            "orders": 0,
        }

    units = {}
    def tag(e):
        return (e["m_unitTagIndex"], e["m_unitTagRecycle"])

    def res_sum(score, cat):
        return sum(
            score[f"m_scoreValue{r}{cat}{s}"]
            for r in ("Minerals", "Vespene")
            for s in ("Army", "Economy", "Technology")
        )

    for e in tracker:
        kind = e["_event"].split(".")[-1]
        if kind in ("SUnitBornEvent", "SUnitInitEvent"):
            name = e["m_unitTypeName"].decode()
            owner = e["m_controlPlayerId"]
            units[tag(e)] = (name, owner)
            if owner in players and kind == "SUnitBornEvent" and e["_gameloop"] > 0:
                players[owner]["trained"][name] += 1
        elif kind == "SUnitDoneEvent" and tag(e) in units:
            name, owner = units[tag(e)]
            if owner in players:
                players[owner]["buildings_done"][name] += 1
        elif kind == "SUnitTypeChangeEvent" and tag(e) in units:
            units[tag(e)] = (e["m_unitTypeName"].decode(), units[tag(e)][1])
        elif kind == "SUnitDiedEvent" and tag(e) in units:
            name, owner = units.pop(tag(e))
            killer = e.get("m_killerPlayerId")
            if owner in players:
                players[owner]["lost"][name] += 1
            if killer in players and killer != owner:
                players[killer]["killed"][name] += 1
        elif kind == "SPlayerStatsEvent" and e["m_playerId"] in players:
            sc = e["m_stats"]
            players[e["m_playerId"]]["stats"].append({
                "t": round(e["_gameloop"] / FPS, 1),
                "workers": sc["m_scoreValueWorkersActiveCount"],
                "minerals": sc["m_scoreValueMineralsCurrent"],
                "vespene": sc["m_scoreValueVespeneCurrent"],
                "army_value": sc["m_scoreValueMineralsUsedCurrentArmy"] + sc["m_scoreValueVespeneUsedCurrentArmy"],
                "killed_value": res_sum(sc, "Killed"),
                "lost_value": res_sum(sc, "Lost"),
                "supply": round(sc["m_scoreValueFoodUsed"] / 4096, 1),
                "cap": round(sc["m_scoreValueFoodMade"] / 4096, 1),
            })

    for e in game_ev:
        if e["_event"].endswith(".SCmdEvent"):
            uid = e["_userid"]["m_userId"] + 1
            if uid in players:
                players[uid]["orders"] += 1

    duration_s = round(h["m_elapsedGameLoops"] / FPS, 1)
    return {
        "map": detail["m_title"].decode(),
        "duration_s": duration_s,
        "players": players,
    }


def main():
    run_dir = Path(sys.argv[1])
    rep = parse_replay(run_dir / "match.SC2Replay")
    solo_tr = parse_trace(run_dir / "solo/trace.jsonl")
    tandem_tr = parse_trace(run_dir / "tandem/trace.jsonl")

    print(f"=== MATCH SUMMARY: {rep['map']} ({rep['duration_s']}s = {int(rep['duration_s']//60)}:{int(rep['duration_s']%60):02d}) ===")
    for pid, pl in rep["players"].items():
        last = pl["stats"][-1] if pl["stats"] else {}
        peak_army = max((s["army_value"] for s in pl["stats"]), default=0)
        peak_workers = max((s["workers"] for s in pl["stats"]), default=0)
        tr = solo_tr if pid == 1 else tandem_tr
        print(f"\nPlayer {pid}: {pl['name']} ({pl['race']}) -> {pl['result']}")
        print(f"  Input APM: {tr.get('input_apm')} ({tr.get('actions')} actions / {tr.get('batches')} batches over {tr.get('active_span_s')}s) | Replay SCmdEvents: {pl['orders']}")
        print(f"  Final stats: workers={last.get('workers')} (peak {peak_workers}), supply={last.get('supply')}/{last.get('cap')}, army_val={last.get('army_value')} (peak {peak_army}), killed_val={last.get('killed_value')}, lost_val={last.get('lost_value')}, bank={last.get('minerals')}m/{last.get('vespene')}g")
        print(f"  Buildings completed: {dict(pl['buildings_done'])}")
        print(f"  Units trained:       {dict(pl['trained'])}")
        print(f"  Units killed:        {dict(pl['killed'])}")
        print(f"  Units lost:          {dict(pl['lost'])}")

    conv_path = run_dir / "tandem/conversation.txt"
    lines = [f"[{t:6.1f}s] {who}: {msg}" for t, who, msg in tandem_tr.get("planner_events", [])]
    conv_path.write_text("\n".join(lines) + "\n")
    print(f"\nWrote {len(lines)} planner events to {conv_path}")


if __name__ == "__main__":
    main()
