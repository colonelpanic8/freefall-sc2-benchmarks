# Simple64 vs. Very Hard AI (`simple64-very-hard`)

This suite benchmarks three agent configurations against StarCraft II's built-in **Very Hard (level 7)** Terran macro AI on **Simple64**, using identical map seed `2334553490`, identical 1280×720 PySC2 human viewer controls (pixels, mouse, and keyboard only), and the same researched opening ([prepare.txt](prepare.txt)).

## Summary Results

| Arm | Outcome | Duration | Input APM | SC2 Orders | Kills / Losses (Units) | Resources Destroyed | Resources Lost | Final Army (vs AI) | Artifacts |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Tandem** (`freefall` continuous planner + Skydive) | **Victory** | **8:55** (`535.5s`) | 70.1 (`214/626` overlapped with 59 reviews) | 119 | 95 / 32 | **7,675** | 1,600 | 2,250 vs 0 | [replay](tandem/game.SC2Replay) · [metrics](tandem/metrics.json) · [transcript](tandem/conversation.txt) |
| **Solo Skydive** (shared brief, no planner) | **Victory** | **7:50** (`469.5s`) | 77.3 | 88 | 80 / 18 | 5,800 | 900 | 2,100 vs 0 | [replay](solo/game.SC2Replay) · [metrics](solo/metrics.json) |
| **GPT-6.2 Sol** (`ultrafast`, still screenshots) | Unfinished (losing) | 12:00 cap (`719.0s`) | 58.8 | 177 | 46 / 79 | 2,700 | 5,475 | 50 vs 4,075 | [replay](sol-ultrafast/game.SC2Replay) · [metrics](sol-ultrafast/metrics.json) |

## Highlight Video & Interactive Comparison

- **Edited highlight clip of Tandem's 8:55 comeback win:** [highlights/very-hard-win.mp4](highlights/very-hard-win.mp4) (13 MB, annotated with live parent calls and Skydive replies after the first push was repelled at the ramp).
- **Interactive multi-metric chart:** [comparison.html](comparison.html) (open locally in any browser to scrub across supply, army value, workers, kills, orders, and conversation timeline).

| Tandem at `4:00` (first ramp push) | Tandem at `8:00` (breaking enemy expansions) |
| --- | --- |
| ![Tandem 4m](tandem/screenshots/snap_240.png) | ![Tandem 8m](tandem/screenshots/snap_480.png) |

## Key Takeaway

On a small 1-base map with a strong pre-researched Marine rush against a predictable built-in AI, **both** Skydive configurations defeated Very Hard cleanly (whereas still-screenshot Sol ultrafast fell far behind in army trades and macro). Crucially, Tandem's continuous queue architecture kept Skydive acting during **214 of 626 inputs** while 59 parent reviews ran in parallel, recovering from two repelled pushes to destroy all three enemy Command Centers.

To test whether live strategic planning actually outperforms solo ultrafast execution when openings clash and mid-game adaptation is required, we built the direct head-to-head series in [../automaton-le-h2h/](../automaton-le-h2h/README.md).

## Analysis Scripts

Offline replay and metric scripts live in [scripts/](scripts/):

- `scripts/metrics.py` — Parses `.SC2Replay` tracker/game events into `metrics.json`.
- `scripts/analyze.py` — Summarizes input timing, APM, and planner-review overlap.
- `scripts/conversation.py` — Formats parent–child transcripts from session traces.
- `scripts/compare.py` — Generates `comparison.html` from completed run directories.
- `scripts/screen.py` — Still-screenshot input bridge used by the `Sol ultrafast` arm.
