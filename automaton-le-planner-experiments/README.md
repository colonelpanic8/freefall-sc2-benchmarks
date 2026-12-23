# Planner Experiments on Automaton LE

Six 15-minute Terran mirror matches comparing versions of `freefall`'s live planner against each other. Both sides use the same operator settings, map, seed and color-neutral brief. They test how the parent should direct Skydive, and why Skydive sits idle.

**No match produced a winner.** All six reached the time limit. Read the final numbers as who was ahead at the cutoff.

| Match | Red | Blue | Supply | Workers | Army value | Enemy value destroyed | Game orders | Time idle | Longest idle stretch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Exp 1](exp1-continuous-vs-priorities/) | Continuous | Priorities | **107** – 84 | 34 – 34 | **4,975** – 3,100 | 5,225 – **6,100** | **301** – 226 | **28%** – 50% | **15s** – 25s |
| [Exp 2](exp2-sol-vs-astra/) | GPT-6.2 Sol, ultrafast | GPT-6.3 Astra, priority | 72 – **120** | 32 – **35** | 2,800 – **6,650** | 4,150 – **6,375** | 285 – **329** | **31%** – 32% | **12s** – 19s |
| [Exp 3a](exp3a-reminders-v1-blue/) | Old build | Reminders v1 | 95 – **110** | 27 – **39** | 4,850 – **5,475** | **6,250** – 5,050 | 274 – **292** | 39% – **21%** | 18s – 18s |
| [Exp 3b](exp3b-reminders-v1-red/) | Reminders v1 | Old build | 24 – **126** | 12 – **34** | 825 – **6,925** | 3,600 – **11,125** | 278 – **311** | **24%** – 36% | 17s – 17s |
| [Exp 4a](exp4a-reminders-v2-blue/) | Old build | Reminders v2 | 65 – **113** | 32 – **47** | 2,225 – **4,300** | **8,675** – 8,375 | **325** – 303 | 24% – **14%** | 21s – **7s** |
| [Exp 4b](exp4b-reminders-v2-red/) | Reminders v2 | Old build | 90 – **93** | 21 – **33** | **4,825** – 4,125 | 7,000 – **7,675** | 272 – **359** | **19%** – 20% | **9s** – 15s |

Each cell is Red – Blue. Time idle is the share of the session spent in gaps of more than two seconds between inputs.

Charts: [experiments 1 and 2](charts/exp1_exp2_comparison.html), [experiment 4](charts/exp4_comparison.html).

## What we learned

- **Continuous beat Priorities.** Priorities mode gave Skydive a standing list to loop and mostly left it alone. Skydive still stopped, and stayed idle for half the match. The mode was not added to `freefall`. Its source is in the [patch](../patches/README.md).
- **Experiment 1 does not show that frequent planning is better in itself.** Skydive's turn ends when it runs out of work, and little besides a new message restarts it. Every planner message was therefore also a wake-up call.
- **Reminders fix long stalls.** They mainly suit games like this, so they stay in the [patch](../patches/README.md) and are not in `freefall`. After two quiet seconds, `freefall` resends a short routine without a model call. In v1 only 43 of 96 reminders restarted Skydive within 1.5 seconds, because it ignored messages that did not restate its directive. In v2 it was 93 of 95.
- **Stronger play is unproven.** The final build led one match at the cutoff and was about even in the other. It issued fewer game orders in both. The parent also sent it about 20% fewer messages (58 vs 73 and 56 vs 72). That may be part of the reason, but it has not been tested.
- **Reports were discarding good orders.** The old check treated "Depot foundation confirmed" and "under attack" as reasons to drop finished orders. Now only questions and blockers do.

## Limits

- Each comparison has one or two matches on a single seed. That is too few to rank builds.
- Experiments 1 and 2 were not repeated with sides swapped.
- In experiment 2, Sol planned every 5 seconds and Astra every 10, so it compares setups, not only models.
- Experiment 4 ran about 4% slower than real time, equally for both sides.
- Experiments 3 and 4 each ran two matches at once on one computer.

## Files

Each match has its replay, `metrics.json`, setup, both transcripts and prompts, and screenshots at 10:00 and 15:00. In the data files the players are named `Baseline` (old build), `Keepalive` (v1) and `Keepalive2` (v2). `binary.txt` identifies each build by checksum.

[scripts/run_binary_h2h.sh](scripts/run_binary_h2h.sh) plays two builds against each other. [scripts/run_tandem_h2h.sh](scripts/run_tandem_h2h.sh) compares settings on one build. Both start metered Skydive and Codex sessions.

```sh
RED_BIN=/path/to/old/freefall BLUE_BIN=/path/to/new/freefall \
RED_LABEL=Old BLUE_LABEL=New BLUE_MODE=continuous \
RED_TIER=priority BLUE_TIER=priority SC2_MAX_MINUTES=15 \
  ./scripts/run_binary_h2h.sh my-match
"$SC2_HOME/.venv/bin/python" ./scripts/analyze_tandem_h2h.py ./my-match
python3 ./scripts/nudge_response.py my-match/*/trace.jsonl
```

Priorities mode and reminders need a build from the [patch](../patches/README.md). Point `FREEFALL_REPO` at that checkout for the analysis, so its trace script counts reminders separately.

Put `freefall-rtc` and `freefall-wayland` beside each `freefall` binary. The analysis needs the raw traces, which stay on the machine that ran the match.
