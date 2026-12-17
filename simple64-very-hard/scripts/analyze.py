#!/usr/bin/env python3
"""Summarize a single Freefall session, pairing command IDs with completion times."""

import itertools
import json
import os
import statistics as st
import sys
from collections import Counter
from pathlib import Path

os.umask(0o077)


def analyze(p):
    rows = [json.loads(row) for row in (p / "trace.jsonl").read_text().splitlines()]
    t0 = min(
        (
            r["ts"] - r["event"]["results"][-1]["timestamp"] / 1e6
            for r in rows
            if r["event"].get("type") == "computer.command.results"
            and r["event"]["results"]
        ),
        default=rows[0]["ts"],
    )
    duration = rows[-1]["ts"] - t0
    reviews = []
    commands, results = {}, {}
    transcript = []
    sent, receipts = {}, {}
    batches = 0
    for row in rows:
        ev = row["event"]
        t = row["ts"] - t0
        kind = ev.get("type")
        if kind == "computer.commands":
            batches += 1
            for u in ev.get("updates", []):
                if u["op"] == "ready":
                    commands.setdefault(u["command_id"], (t, u["command"]))
        if kind == "computer.command.results":
            for result in ev["results"]:
                results.setdefault(result["command_id"], result)
        if kind == "planner.review":
            reviews.append((t, ev))
            if not ev["sent_event_id"]:
                transcript.append((t, "Parent", ev["tool"] + " " + ev.get("text", "")))
        if kind == "input.text.append":
            sent[ev["event_id"]] = t
            transcript.append((t, "Parent", ev["text"]))
        if kind == "input.accepted" and ev["client_event_id"] in sent:
            receipts[ev["client_event_id"]] = t
        if kind == "computer.label.updated":
            s = ev.get("title") or ev.get("text") or ev.get("label", "")
            if s.startswith("[To Planner]"):
                transcript.append((t, "Skydive", s))
        if row["dir"] == "failure" or (
            row["dir"] == "ui" and "Review failed" in ev.get("message", "")
        ):
            transcript.append((t, "Error", ev["message"]))
    inputs, delays = [], []
    completed = Counter()
    failures = Counter()
    for key, (t, cmd) in commands.items():
        k = cmd["type"].removeprefix("computer.")
        r = results.get(key, {})
        if r.get("status") != "succeeded":
            failures[(k, r.get("status", "unfinished"))] += 1
            continue
        completed[k] += 1
        et = r["timestamp"] / 1_000_000
        if k in ("click", "drag", "press", "hold"):
            inputs.append(et)
            delays.append(et - t)
        if k == "ink" and cmd.get("text", "").strip().startswith("[To Planner]"):
            transcript.append((et, "Skydive", cmd["text"]))
    inputs.sort()
    marks = [0] + inputs + [duration]
    gaps = [t - s for s, t in itertools.pairwise(marks)]
    ack_time = [(t - sent[k]) * 1000 for k, t in receipts.items()]
    seconds = round(duration)
    active = len({int(t) for t in inputs})
    print(
        p.name,
        f"wall {duration:.2f}s, {batches} batches, {len(commands)} ready, {len(results)} results",
    )
    print("completed", dict(completed), "failures", dict(failures))
    print(
        f"{len(inputs)} inputs, {len(inputs) * 60 / seconds:.1f} input APM, {active} input-seconds, {max(gaps):.1f}s longest gap, {sum(max(g - 5, 0) for g in gaps):.1f}s beyond 5s per gap"
    )
    if delays:
        print(
            "median/max completion latency (ms)",
            round(st.median(delays) * 1000),
            round(max(delays) * 1000),
        )
    if sent:
        print(
            "sent/ack",
            len(sent),
            len(receipts),
            "median ack ms",
            round(st.median(ack_time)) if ack_time else None,
        )
    if reviews:
        print(
            "reviews",
            dict(Counter(e["tool"] for t, e in reviews)),
            "median/p90 model ms",
            round(st.median(e["elapsed_ms"] for t, e in reviews)),
            round(st.quantiles([e["elapsed_ms"] for t, e in reviews], n=10)[8])
            if len(reviews) > 1
            else None,
        )
    bins = [sum(t0 <= t < t0 + 30 for t in inputs) for t0 in range(0, seconds, 30)]
    print("30s counts", bins)
    overlaps = sum(
        any(sec - e["elapsed_ms"] / 1000 <= t <= sec for sec, e in reviews)
        for t in inputs
    )
    if reviews:
        print(
            "inputs completed during review",
            overlaps,
            "in",
            round(sum(e["elapsed_ms"] for sec, e in reviews) / 1000, 1),
            "s",
        )

    if p.resolve().parent == Path(__file__).resolve().parent:
        (p / "conversation.txt").write_text(
            "".join(
                f"{sec:6.1f}s  {speaker:8} {text.rstrip()}\n"
                for sec, speaker, text in sorted(transcript)
            )
        )
        (p / "summary.json").write_text(
            json.dumps(
                {
                    "overlaps": overlaps,
                    "duration": duration,
                    "inputs": len(inputs),
                    "active_seconds": active,
                    "apm": len(inputs) * 60 / seconds,
                    "maxgap": max(gaps),
                    "breakdown": completed,
                    "failures": sum(failures.values()),
                    "batches": batches,
                    "reviews": Counter(e["tool"] for t, e in reviews),
                    "sent": len(sent),
                    "accepted": len(receipts),
                    "per_30s": bins,
                    "times": inputs,
                    "latencies": delays,
                    "review_times": [
                        {
                            "t": t,
                            "tool": e["tool"],
                            "sent": bool(e["sent_event_id"]),
                            "elapsed_ms": e["elapsed_ms"],
                            "idle": e.get("input_idle_seconds"),
                        }
                        for t, e in reviews
                    ],
                },
                indent=2,
            )
            + "\n"
        )


for name in sys.argv[1:]:
    analyze(Path(name))
