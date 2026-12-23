"""How quickly input resumes after reminders and after planner orders."""
import json, sys
IN = {"computer.click", "computer.drag", "computer.press", "computer.hold"}
q = lambda v, p: round(sorted(v)[min(len(v) - 1, int(len(v) * p))], 2) if v else None
for path in sys.argv[1:]:
    inputs, nudges, orders, ids = [], [], [], set()
    for line in open(path):
        r = json.loads(line); e = r["event"]
        if not isinstance(e, dict): continue
        if e.get("type") == "computer.commands":
            inputs += [r["ts"] for u in e["updates"] if u["op"] == "ready" and u["command"]["type"] in IN]
        elif e.get("type") == "planner.nudge": ids.add(e["sent_event_id"])
        elif e.get("type") == "input.text.append" and r["dir"] == "out":
            (nudges if e["event_id"] in ids else orders).append(r["ts"])
    def after(ts):
        waits = [next((i - t for i in inputs if i > t), 99) for t in ts]
        burst = [sum(t < i <= t + 5 for i in inputs) for t in ts]
        return f"n={len(ts)} resume p50/p90 {q(waits,.5)}/{q(waits,.9)}s within1.5s {sum(w<1.5 for w in waits)} inputs in next 5s p50 {q(burst,.5)}"
    print(path, "\n  nudges", after(nudges), "\n  orders", after(orders))
