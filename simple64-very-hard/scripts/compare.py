import json
import os
import sys
from pathlib import Path

os.umask(0o077)


def details(name, mode):
    p = Path(name)
    s = json.loads((p / "summary.json").read_text())
    m = json.loads((p / "metrics.json").read_text())
    events = (
        [json.loads(line) for line in (p / "trace.jsonl").read_text().splitlines()]
        if (p / "trace.jsonl").is_file()
        else []
    )
    origin = min(
        (
            r["ts"] - r["event"]["results"][-1]["timestamp"] / 1e6
            for r in events
            if r["event"].get("type") == "computer.command.results"
            and r["event"]["results"]
        ),
        default=0,
    )
    acks = {
        r["event"]["client_event_id"]: r["ts"]
        for r in events
        if r["event"].get("type") == "input.accepted"
    }
    commands = {
        u["command_id"]: u["command"]
        for r in events
        if r["event"].get("type") == "computer.commands"
        for u in r["event"]["updates"]
        if u["op"] == "ready"
    }
    sent = {
        r["event"]["event_id"]: r
        for r in events
        if r["event"].get("type") == "input.text.append"
    }
    messages = []
    for r in events:
        e = r["event"]
        if e.get("type") == "planner.review":
            k = e["sent_event_id"]
            label = {
                "set_plan": "Opening orders" if not messages else "New orders",
                "update_queue": "Updated priorities",
                "message_skydive": "Message",
                "set_directive": "Directive",
                "wait_for_update": "Silent review",
            }.get(e["tool"], e["tool"])
            label += f" · {e['elapsed_ms'] / 1000:.1f}s review"
            message = ""
            if k:
                wire = sent[k]
                label += " · " + (
                    f"received in {max(0, round((acks[k] - wire['ts']) * 1000))} ms"
                    if k in acks
                    else "no receipt"
                )
                message = wire["event"]["text"]
                if e.get("queue"):
                    formatted = [f"{i}. {s}" for i, s in enumerate(e["queue"], 1)]
                    tail = " Queue: " + " ".join(formatted)
                    assert message.endswith(tail)
                    head = message.removesuffix(tail)
                    if e["tool"] == "update_queue":
                        head = "Same standing orders"
                    message = (
                        head.removeprefix("[Planner] Directive: ")
                        + "\n"
                        + "\n".join(formatted)
                    )
            elif not e.get("applied", True):
                label += " · skipped"
            elif e["tool"] != "wait_for_update":
                message = e.get("text", "")
            messages.append([round(r["ts"] - origin, 2), "Parent", label, message])
        if e.get("type") == "computer.label.updated":
            text = e.get("title") or e.get("text") or e.get("label", "")
            if text.startswith("[To Planner]"):
                messages.append(
                    [
                        round(r["ts"] - origin, 2),
                        "Skydive",
                        "Report",
                        text.removeprefix("[To Planner]").strip(),
                    ]
                )
        if e.get("type") == "computer.command.results":
            for result in e["results"]:
                command = commands[result["command_id"]]
                text = command.get("text", "").strip()
                if (
                    command["type"] == "computer.ink"
                    and result["status"] == "succeeded"
                    and text.startswith("[To Planner]")
                ):
                    messages.append(
                        [
                            round(result["timestamp"] / 1e6, 2),
                            "Skydive",
                            "Report",
                            text.removeprefix("[To Planner]").strip(),
                        ]
                    )
    w = m["window"]
    lines = {
        "marines": m["trained"].get("Marine", []),
        "orders": m["orders"],
        "inputs": [round(t, 2) for t in s["times"][: w["inputs"]]],
        "kills": sorted(t for times in m["killed"].values() for t in times),
        "barracks": m["finished"].get("Barracks", []),
        "scvs": m["trained"].get("SCV", []),
    }
    for key in (
        "killed_value",
        "lost_value",
        "army_value",
        "workers",
        "minerals",
        "supply",
    ):
        lines[key] = [[row["at"], row[key]] for row in m["stats"]]
    lines["net"] = [
        [row["at"], row["killed_value"] - row["lost_value"]] for row in m["stats"]
    ]
    opp = {row["at"]: row for row in m["opponent"]}
    for key in ["army_value", "workers", "supply"]:
        lines["delta_" + key] = [
            [r["at"], r[key] - opp[r["at"]][key]] for r in m["stats"] if r["at"] in opp
        ]
        assert lines["delta_" + key], f"Missing paired stats for {name}"
    last = m["stats"][-1]
    assert len(lines["inputs"]) == w["inputs"] and sorted(s["times"]) == s["times"]
    return {
        "end": last,
        "name": mode,
        "apm": w["apm"],
        "gap": w["maxgap"],
        "duration": w["seconds"],
        "game": m["seconds"],
        "total": m["totals"],
        "check": m["checkpoints"],
        "lines": lines,
        "result": m["result"],
        "messages": sorted(messages),
        "overlap": w["overlap"],
        "sent": s["sent"],
        "accepted": s["accepted"],
        "opponent": m["opponent"][-1],
        "reviews": w["reviews"],
    }


def compare(*args):
    output = args[-1]
    directories = args[:-1]
    assert len(directories) in (2, 3)
    for filename in ["task.txt", "seed.txt", "difficulty.txt"]:
        assert len({Path(d, filename).read_bytes() for d in directories}) == 1, filename
    assert len({Path(d, "binary.txt").read_bytes() for d in directories[:2]}) == 1
    raw = [json.loads(Path(d, "metrics.json").read_text()) for d in directories]
    for x in raw[1:]:
        assert (
            raw[0]["settings"] == x["settings"] and raw[0]["version"] == x["version"]
        ), "Different opponent, seed, spawn or version"
    settings = raw[0]["settings"]
    level = {
        1: "Very Easy",
        5: "Hard",
        6: "Harder",
        7: "Very Hard",
        10: "Cheat Insane",
    }[settings["difficulty"]]
    assert Path(
        directories[0], "difficulty.txt"
    ).read_text().strip() == level.lower().replace(" ", "_")
    players = ["Tandem", "Skydive", "Sol ultrafast"]
    runs = [details(d, players[i]) for i, d in enumerate(directories)]
    assert runs[0]["messages"] and all(not r["messages"] for r in runs[1:])

    def policy(d):
        path = Path(d, "brief-mode.txt")
        return path.read_text().strip() if path.exists() else "shared"

    modes = {policy(d) for d in directories}
    assert len(modes) == 1 and modes <= {"planner", "shared"}, (
        "Different brief settings"
    )
    private = modes == {"planner"}
    if private:
        opening = Path(directories[0], "planner-brief.txt").read_text()
        assert all(not Path(d, "planner-brief.txt").exists() for d in directories[1:])
    else:
        opening = (
            Path(directories[0], "task.txt")
            .read_text()
            .split("Pregame strategy brief (advisory, adjust to the screen):\n")[1]
            .split("Play StarCraft II as Terran")[0]
        )
    data = {
        "runs": runs,
        "opening": opening.replace("**", "").strip(),
        "plannerOnly": private,
        "level": level,
        "seed": Path(directories[0], "seed.txt").read_text().strip(),
    }
    html = (
        Path("sc2.template")
        .read_text()
        .replace(
            "__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
        )
    )
    Path(output).write_text(html)
    print(output)
    for r in runs:
        print(
            r["name"],
            r["result"],
            r["game"],
            "s",
            r["apm"],
            "APM",
            r["end"]["killed_value"],
            "killed",
            r["end"]["lost_value"],
            "lost",
        )


if __name__ == "__main__":
    compare(*sys.argv[1:])
