#!/usr/bin/env python3
import json
import sys
from pathlib import Path
from statistics import median

for d in sys.argv[1:]:
    commands, times, offsets = {}, {}, []
    for line in Path(d, "trace.jsonl").read_text().splitlines():
        r = json.loads(line)
        e = r["event"]
        if e.get("type") == "computer.commands":
            for u in e["updates"]:
                if u["op"] == "ready":
                    commands.setdefault(
                        u["command_id"],
                        [
                            u["command"]["type"].removeprefix("computer."),
                            r["ts"],
                            u["command"].get("ms"),
                        ],
                    )
        if e.get("type") == "computer.command.results":
            for out in e["results"]:
                if out["status"] == "succeeded":
                    times[out["command_id"]] = out["timestamp"] / 1e6
            offsets.append(r["ts"] - e["results"][-1]["timestamp"] / 1e6)
    if not offsets:
        continue
    origin = min(offsets)
    print(d)
    for name, group in [
        ("sleep", ("sleep",)),
        ("click", ("click",)),
        ("input", ("click", "drag", "press", "hold")),
    ]:
        v = [
            (times[i] - (at - origin), at - origin, times[i], ms)
            for i, (kind, at, ms) in commands.items()
            if kind in group and i in times
        ]
        if not v:
            continue
        worst = max(v)
        print(
            name,
            len(v),
            "p50",
            round(median(a for a, *_ in v), 3),
            "max",
            round(worst[0], 3),
            "at",
            round(worst[1], 2),
            "done",
            round(worst[2], 2),
        )
