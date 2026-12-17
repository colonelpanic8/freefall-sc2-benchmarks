import json
import os
import sys
from collections import Counter
from pathlib import Path

from mpyq import MPQArchive
from s2protocol import versions

os.umask(0o077)
FPS = 22.4


def load(p):
    a = MPQArchive(str(p / "game.SC2Replay"))
    h = versions.latest().decode_replay_header(a.header["user_data_header"]["content"])
    protocol = versions.build(h["m_version"]["m_baseBuild"])
    detail = protocol.decode_replay_details(a.read_file("replay.details"))
    events = list(
        protocol.decode_replay_tracker_events(a.read_file("replay.tracker.events"))
    )
    actions = list(
        protocol.decode_replay_game_events(a.read_file("replay.game.events"))
    )
    init = protocol.decode_replay_initdata(a.read_file("replay.initData"))[
        "m_syncLobbyState"
    ]
    lobby = init["m_lobbyState"]
    ai = lobby["m_slots"][1]
    settings = {
        "seed": lobby["m_randomSeed"],
        "difficulty": ai["m_difficulty"],
        "ai_build": ai["m_aiBuild"],
        "map_checksum": init["m_gameDescription"]["m_mapFileSyncChecksum"],
        "speed": detail["m_gameSpeed"],
        "races": [player["m_race"].decode() for player in detail["m_playerList"]],
        "spawn": {
            str(e["m_controlPlayerId"]): [e["m_x"], e["m_y"]]
            for e in events
            if e["_gameloop"] == 0 and e.get("m_unitTypeName") == b"CommandCenter"
        },
    }
    return h, detail, events, actions, settings


def summarize(p):
    h, d, events, actions, settings = load(p)
    assert (
        d["m_playerList"][0]["m_name"] == b"Commander" and len(d["m_playerList"]) == 2
    )
    assert d["m_title"] == b"Simple Test Map 64x64"
    me = next(
        e
        for e in events
        if e["_event"].endswith(".SPlayerSetupEvent") and e["m_slotId"] == 0
    )
    player, controller = me["m_playerId"], me["m_userId"]
    assert controller is not None and player == 1
    assert (
        settings["difficulty"] == 7
        and settings["ai_build"] == 5
        and settings["races"] == ["Terran", "Terran"]
    ), settings
    result = {0: "Unfinished", 1: "Victory", 2: "Defeat", 3: "Tie"}.get(
        d["m_playerList"][0]["m_result"], "Unknown"
    )

    def t(e):
        return round(e["_gameloop"] / FPS, 2)

    def tag(e):
        return (e["m_unitTagIndex"], e["m_unitTagRecycle"])

    units = {}
    base_tags = {}
    bases = {}
    trained, initial, initiated, finished, killed, lost = ({} for _ in range(6))
    stats = []
    opponent = []

    def resources(score, category):
        return sum(
            score[f"m_scoreValue{res}{category}{sector}"]
            for res in ("Minerals", "Vespene")
            for sector in ("Army", "Economy", "Technology")
        )

    def add(series, name, e):
        series.setdefault(name, []).append(t(e))

    for e in events:
        kind = e["_event"].split(".")[-1]
        if kind in ("SUnitBornEvent", "SUnitInitEvent"):
            name = e["m_unitTypeName"].decode()
            owner = e["m_controlPlayerId"]
            units[tag(e)] = (name, owner)
            if name == "CommandCenter" and owner == 2:
                base_tags[tag(e)] = "main" if e["_gameloop"] == 0 else "expansion"
            if owner != player or name.startswith("Beacon"):
                continue
            if kind == "SUnitInitEvent":
                add(initiated, name, e)
            elif e["_gameloop"] == 0:
                add(initial, name, e)
            else:
                add(trained, name, e)
        elif kind == "SUnitDoneEvent":
            name, owner = units[tag(e)]
            if owner == player:
                add(finished, name, e)
        elif kind == "SUnitTypeChangeEvent" and tag(e) in units:
            units[tag(e)] = (e["m_unitTypeName"].decode(), units[tag(e)][1])
        elif kind == "SUnitDiedEvent" and tag(e) in units:
            name, owner = units.pop(tag(e))
            if owner == 2 and e.get("m_killerPlayerId") == player:
                add(killed, name, e)
                if tag(e) in base_tags:
                    bases.setdefault(base_tags[tag(e)], t(e))
            elif owner == player and e.get("m_killerPlayerId") == 2:
                add(lost, name, e)
        elif kind == "SPlayerStatsEvent" and e["m_playerId"] in (1, 2):
            scores = e["m_stats"]
            side = stats if e["m_playerId"] == player else opponent
            side.append(
                {
                    "at": t(e),
                    "workers": scores["m_scoreValueWorkersActiveCount"],
                    "killed_value": resources(scores, "Killed"),
                    "lost_value": resources(scores, "Lost"),
                    "army_value": scores["m_scoreValueMineralsUsedCurrentArmy"]
                    + scores["m_scoreValueVespeneUsedCurrentArmy"],
                    "minerals": e["m_stats"]["m_scoreValueMineralsCurrent"],
                    "supply": e["m_stats"]["m_scoreValueFoodUsed"] / 4096,
                    "cap": e["m_stats"]["m_scoreValueFoodMade"] / 4096,
                }
            )
    actions = [e for e in actions if e["_userid"]["m_userId"] == controller]
    orders = [t(e) for e in actions if e["_event"].endswith(".SCmdEvent")]
    selections = [
        t(e) for e in actions if e["_event"].endswith(".SSelectionDeltaEvent")
    ]
    duration = round(h["m_elapsedGameLoops"] / FPS, 2)

    def nth(series, key, n=1):
        vals = series.get(key, [])
        return vals[n - 1] if len(vals) >= n else None

    assert len(initial["SCV"]) == 12 and len(initial["CommandCenter"]) == 1
    checkpoints = {
        "depot": nth(finished, "SupplyDepot"),
        "rax": nth(finished, "Barracks"),
        "three_rax": nth(finished, "Barracks", 3),
        "scv16": nth(trained, "SCV", 4),
        "scv19": nth(trained, "SCV", 7),
        "ten_marines": nth(trained, "Marine", 10),
        "sixteen_marines": nth(trained, "Marine", 16),
        "first_marine": nth(trained, "Marine"),
        "six_marines": nth(trained, "Marine", 6),
        "first_kill": min((v[0] for v in killed.values()), default=None),
        "main": bases.get("main"),
        "expansion": bases.get("expansion"),
    }
    totals = {
        "scv": len(trained.get("SCV", [])),
        "marines": len(trained.get("Marine", [])),
        "depots": len(finished.get("SupplyDepot", [])),
        "barracks": len(finished.get("Barracks", [])),
        "kills": sum(map(len, killed.values())),
        "losses": sum(map(len, lost.values())),
        "orders": len(orders),
        "selections": len(selections),
    }
    window = {}
    if (p / "ui.jsonl").exists():
        rows = [json.loads(line) for line in (p / "ui.jsonl").read_text().splitlines()]
        start = json.loads((p / "started.json").read_text())
        origin = start["ts"]
        entries = [
            row
            for row in rows
            if row["kind"] in ("drag", "click", "press", "hold")
            and row["clock"] >= start["clock"]
        ]
        inputs = [row["clock"] - start["clock"] for row in entries]
        end = min(
            d["m_timeUTC"] / 10**7 - 11644473600 - origin,
            json.loads((p / "player.json").read_text())["seconds"],
        )
        s = {
            "duration": end,
            "inputs": len(inputs),
            "times": inputs,
            "breakdown": dict(Counter(row["kind"] for row in entries)),
            "review_times": [],
            "overlaps": 0,
            "sent": 0,
            "accepted": 0,
        }
        (p / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    elif (p / "trace.jsonl").exists() and (p / "summary.json").exists():
        trace = [
            json.loads(row) for row in (p / "trace.jsonl").read_text().splitlines()
        ]
        s = json.loads((p / "summary.json").read_text())
        origin = min(
            row["ts"] - row["event"]["results"][-1]["timestamp"] / 1e6
            for row in trace
            if row["event"].get("type") == "computer.command.results"
            and row["event"]["results"]
        )
    else:
        raise RuntimeError("Expected a controller log and summary, or UI events")
    if s:
        recorded = d["m_timeUTC"] / 10**7 - 11644473600 - origin
        end = min(s["duration"], recorded)
        assert 0 < end <= s["duration"]
        times = [x for x in s["times"] if x <= end]
        intervals = list(zip([0] + times, times + [end]))
        reviews = [
            r for r in s["review_times"] if r["t"] - r["elapsed_ms"] / 1e3 <= end
        ]
        overlaps = sum(
            any(r["t"] - r["elapsed_ms"] / 1e3 <= x <= r["t"] for r in reviews)
            for x in times
        )
        window = {
            "seconds": round(end, 3),
            "inputs": len(times),
            "apm": round(len(times) * 60 / end, 2),
            "overlap": overlaps,
            "reviews": len(reviews),
            "maxgap": round(max(v - u for u, v in intervals), 2),
            "first_input": times[0] if times else None,
            "excluded_after_end": len(s["times"]) - len(times),
            "cutoff": recorded,
        }
        print("Play window", window)
    metrics = {
        "settings": settings,
        "window": window,
        "map": d["m_title"].decode(),
        "version": h["m_version"],
        "result": result,
        "seconds": duration,
        "totals": totals,
        "checkpoints": checkpoints,
        "initial": initial,
        "trained": trained,
        "started": initiated,
        "finished": finished,
        "killed": killed,
        "lost": lost,
        "orders": orders,
        "selections": selections,
        "stats": stats,
        "opponent": opponent,
    }
    print(p.name, duration, result, totals)
    print(checkpoints, stats[-1] if stats else None)
    (p / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        summarize(Path(name))
