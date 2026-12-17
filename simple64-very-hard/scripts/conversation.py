"""Render public planner calls and operator reports in time order without private session details."""

import json
import os
import sys
from pathlib import Path

os.umask(0o077)


def render(name):
    p = Path(name)
    rows = [json.loads(line) for line in (p / "trace.jsonl").read_text().splitlines()]
    zero = min(
        (
            r["ts"] - r["event"]["results"][-1]["timestamp"] / 1e6
            for r in rows
            if r["event"].get("type") == "computer.command.results"
            and r["event"]["results"]
        ),
        default=rows[0]["ts"],
    )
    acks = {
        r["event"]["client_event_id"]: r["ts"]
        for r in rows
        if r["event"].get("type") == "input.accepted"
    }
    messages = {
        r["event"]["event_id"]: r
        for r in rows
        if r["event"].get("type") == "input.text.append"
    }
    commands = {
        u["command_id"]: u["command"]
        for r in rows
        if r["event"].get("type") == "computer.commands"
        for u in r["event"]["updates"]
        if u["op"] == "ready"
    }
    lines = []
    for r in rows:
        e = r["event"]
        t = r["ts"] - zero
        if e.get("type") == "planner.review":
            k = e["sent_event_id"]
            dt = e["elapsed_ms"] / 1e3
            note = f"{e['tool']} · {dt:.2f}s review"
            if k is not None:
                m = messages[k]
                note += (
                    f" · receipt in {1000 * (acks[k] - m['ts']):.0f} ms"
                    if k in acks
                    else " · no receipt"
                )
                msg = m["event"]["text"]
                if e["queue"]:
                    tail = " Queue: " + " ".join(
                        f"{i}. {s}" for i, s in enumerate(e["queue"], 1)
                    )
                    assert msg.endswith(tail)
                    header = msg.removesuffix(tail)
                    msg = (
                        header
                        + "\n"
                        + "\n".join(
                            f"    {i}. {s}" for i, s in enumerate(e["queue"], 1)
                        )
                    )
                note += "\n  " + msg + "\n"
            elif e.get("applied") is False:
                note += " · skipped because duplicate or stale"
            elif e["tool"] == "wait_for_update":
                note += " · no message"
            else:
                note += " · " + e.get("text", "")
            lines.append((t, "Parent", note))
        if e.get("type") == "computer.label.updated":
            s = e.get("title") or e.get("text") or e.get("label", "")
            if s.startswith("[To Planner]"):
                lines.append((t, "Skydive", s))
        if e.get("type") == "computer.command.results":
            for out in e["results"]:
                c = commands[out["command_id"]]
                s = c.get("text", "").strip()
                if (
                    c["type"] == "computer.ink"
                    and out["status"] == "succeeded"
                    and s.startswith("[To Planner]")
                ):
                    lines.append((out["timestamp"] / 1e6, "Skydive", s))
        if r["dir"] == "failure" or (
            r["dir"] == "ui" and "Review failed" in e.get("message", "")
        ):
            lines.append((t, "Error", e["message"]))
    text = (
        "StarCraft II   /   " + name + "   /   seconds from Freefall session start\n\n"
    )
    text += "Messages show the text delivered on the wire, with the queue split into lines.\nA receipt confirms delivery. Silent reviews keep the current orders active.\n\n"
    text += "".join(f"{sec:7.2f}  {who:<9}{note}\n" for sec, who, note in sorted(lines))
    (p / "conversation.txt").write_text(text)


for name in sys.argv[1:]:
    render(name)
