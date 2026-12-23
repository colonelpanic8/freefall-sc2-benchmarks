# freefall-sc2-benchmarks

StarCraft II benchmarks evaluating [`freefall`](https://github.com/colonelpanic8/freefall)'s **continuous strategic planner** ("Tandem") against solo ultrafast screen-control operators ("Solo Skydive" and "Sol ultrafast") — using **pixels, mouse, and keyboard only** (no game APIs or bots).

## Headline Results

1. **Direct Head-to-Head on Automaton LE (`Tandem Astra` vs. `Solo Skydive`) — Tandem sweeps 3–0.**
   - Both sides run the exact same ultrafast vision/control operator (`freefall --reasoning-effort none`, 10 fps video, identical 1280×720 PySC2 human viewer).
   - Solo Skydive receives a blind pre-game strategy crafted by **Claude Fable 5.2**; Tandem receives a blind pre-game brief + live continuous planning every ~10 s by **GPT-6.3 Astra** (without interrupting Skydive's input stream).
   - Across three valid head-to-head matches — including post-match blind replanning where Fable pivoted from Mech (`TANK HAMMER`) → 234-word `Gasless Marine Flood` → `Battlecruiser Rush` — **Tandem won every game**, culminating in an **18:00 total wipe** in Game 4 where Tandem scanned Red's Starports at `6:49`, pivoted live into Missile Turrets + a 2nd Starport + **14 Vikings**, lost **0 SCVs (`47/47`)**, shot down all **6 Battlecruisers**, and reduced Red to a single fleeing lifted Command Center (`137` vs `5` supply, `6,525` vs `0` army).

2. **1v1 vs. Built-in Very Hard AI on Simple64 (`simple64-very-hard/`) — Both Skydive modes beat Very Hard; Sol ultrafast loses.**
   - Given the same researched opening on a small 1-base map (identical seed `2334553490`), **Tandem beat Very Hard AI in 8:55** (coming back after its first push was repelled at the ramp; see [very-hard-win.mp4](simple64-very-hard/highlights/very-hard-win.mp4)) and **Solo Skydive beat Very Hard AI in 7:50**, while **GPT-6.2 Sol ultrafast** (still-screenshot batches) was overwhelmed (`50` vs `4,075` army value at the 12:00 cutoff).
   - That result motivated the Automaton LE head-to-head series: on a full ladder map against an adaptive opponent, memorized openings alone break down and live strategic planning separates the two architectures.

3. **Planner vs. planner on Automaton LE ([automaton-le-planner-experiments/](automaton-le-planner-experiments/README.md)) — long stalls fixed, stronger play unproven.**
   - Six 15-minute matches compared planner modes, models and builds. All reached the time limit without a winner.
   - Local reminders cut the longest idle stretch from 21s to 7s and from 15s to 9s. The final build led one of its two matches at the cutoff and was about even in the other.

---

## Automaton LE Head-to-Head Overview

![Game 4 curves and Head-to-Head series summary](automaton-le-h2h/charts/game4_and_series.png)

| Match | Duration | Solo Plan (Claude Fable 5.2) | Tandem Plan (GPT-6.3 Astra) | Final Supply | Active SCVs | Final Army | Resources Destroyed | SC2 Orders (`SCmdEvents`) | Input APM | Outcome |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Game 1](automaton-le-h2h/game-1/) | 15:00 | [Tank Hammer (900w)](automaton-le-h2h/plans/fable_solo_plan_v1.md) | [Blue Gate](automaton-le-h2h/plans/astra_tandem_plan_v1.md) | **78** – 4 | **33** – 0 | **2,925** – 325 | **8,950** – 2,025 | 240 – 359 | 102.4 – 182.4 | **Tandem dominates** |
| [Game 2](automaton-le-h2h/game-2-aborted-planner-bug/) | 15:00 *(invalid)* | [Marine Flood (234w)](automaton-le-h2h/plans/fable_solo_plan_v2.md) | [Blue Gate](automaton-le-h2h/plans/astra_tandem_plan_v1.md) | 11 – 43 | 3 – 8 | 650 – 1,650 | 4,000 – 3,500 | 80 – 163 | 41.2 – 178.1 | *Planner bug froze Tandem @ 5:05* |
| [Game 3](automaton-le-h2h/game-3/) | 15:00 | [Marine Flood (234w)](automaton-le-h2h/plans/fable_solo_plan_v2.md) | [Blue Gate](automaton-le-h2h/plans/astra_tandem_plan_v1.md) | **66** – 32 | **19** – 14 | **3,475** – 800 | **4,650** – 4,150 | **197** – 190 | 78.2 – 136.0 | **Tandem comeback win** |
| [Game 4](automaton-le-h2h/game-4/) | 18:00 | [BC Rush (313w)](automaton-le-h2h/plans/fable_solo_plan_v3.md) | [Lockstep](automaton-le-h2h/plans/astra_tandem_plan_v2.md) | **137** – 5 | **47** – 5 | **6,525** – 0 | **11,800** – 4,300 | **320** – 232 | 96.3 – 128.8 | **Tandem total wipe (3–0)** |

### Game 4 Final Frame (`17:58`)

| Tandem Astra (Blue) — `137/150` supply, `47` SCVs, clearing Red's main | Solo Skydive (Red) — `5/87` supply, `0` army, last lifted CC fleeing |
| --- | --- |
| ![Tandem at 17:58](automaton-le-h2h/game-4/screenshots/tandem_snap_1080.png) | ![Solo at 17:58](automaton-le-h2h/game-4/screenshots/solo_snap_1080.png) |

---

## Simple64 vs. Very Hard AI Overview

All three arms faced StarCraft II's built-in **Very Hard (level 7)** Terran macro AI on Simple64 with identical map seed `2334553490` and the same researched opening ([prepare.txt](simple64-very-hard/prepare.txt)):

| Arm | Result | Game Time | Input APM | SC2 Orders | Resources Destroyed | Resources Lost | Final Army | Replay |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Tandem** (`freefall` continuous planner) | **Victory** | **8:55** (`535.5s`) | 70.1 (`214/626` overlapped with 59 reviews) | 119 | **7,675** | 1,600 | 2,250 vs 0 | [game.SC2Replay](simple64-very-hard/tandem/game.SC2Replay) |
| **Solo Skydive** (shared brief, no planner) | **Victory** | **7:50** (`469.5s`) | 77.3 | 88 | 5,800 | 900 | 2,100 vs 0 | [game.SC2Replay](simple64-very-hard/solo/game.SC2Replay) |
| **GPT-6.2 Sol** (`ultrafast`, still screenshots) | Unfinished (losing) | 12:00 cap (`719.0s`) | 58.8 | 177 | 2,700 | 5,475 | 50 vs 4,075 | [game.SC2Replay](simple64-very-hard/sol-ultrafast/game.SC2Replay) |

See [simple64-very-hard/README.md](simple64-very-hard/README.md) for full details, the interactive [comparison.html](simple64-very-hard/comparison.html), and the edited highlight video [very-hard-win.mp4](simple64-very-hard/highlights/very-hard-win.mp4).

---

## Engineering Fixes Driven by These Benchmarks

Running live head-to-head benchmarks exposed real architecture issues in `freefall` and the harness that were fixed between matches:

The `freefall` commit IDs below are from the original local branch. The rebased versions are in [freefall#115](https://github.com/colonelpanic8/freefall/pull/115).

1. **Continuous queue overlap (`freefall` `0c6737e`, `2da9fa5`):** Decoupled strategic planning from Skydive's real-time execution loop so the parent updates a rolling queue of 2–4 actionable orders every ~10 s while Skydive keeps playing (over 1/3 of Tandem's inputs occurred *during* planner reviews).
2. **`[To Planner]` overlay accumulation fix (`freefall` `28a9c9e`):** In Game 1, Skydive's `text1` reports stacked as white cards over Tandem's desktop viewport. Routing `text1` replies directly to the parent removed the obstruction completely from Game 2 onward.
3. **Transient continuous review retry & higher queue cap (`freefall` `b76a8d1`):** In Game 2, a single >160-char queue item triggered a hard pause at `5:05`. Raising `MAX_ITEM` to 240 and allowing 3 consecutive transient review failures without revoking the active queue yielded **0 planner errors and 0 pauses** across Games 3 and 4.
4. **Symmetric `F1`/`F2` hotkey remapping ([start_mp.py](automaton-le-h2h/scripts/start_mp.py)):** Skydive's keyboard schema lacked `F1`/`F2`, making global army rallying hard in Games 1–3. Remapping `[` → `F1` (idle worker) and `]` → `F2` (all army) identically for both players in Game 4 boosted Tandem to `320` replay `SCmdEvents` (vs Solo's `232`).

---

## Repository Layout

- [automaton-le-h2h/](automaton-le-h2h/README.md) — Head-to-head series report, blind plans (`plans/`), 2-player loopback harness (`scripts/`), replays, metrics, transcripts, screenshots, and standalone HTML/PNG charts.
- [simple64-very-hard/](simple64-very-hard/README.md) — Simple64 vs. Very Hard AI report, replays, metrics, transcripts, scripts, interactive chart, and 8:55 highlight clip.
- [automaton-le-planner-experiments/](automaton-le-planner-experiments/README.md) — Planner-vs-planner matches, transcripts, charts, and the build-vs-build harness.
- [simple64-pilot/](simple64-pilot/README.md) — The first Very Easy games and an Insane diagnostic.
- [launcher/](launcher/README.md) — NixOS StarCraft II launcher.
- [patches/](patches/README.md) — Experimental `freefall` source that was not merged.
- [scripts/verify_repo.py](scripts/verify_repo.py) — Offline validator checking JSON integrity, required replays, Markdown links, and zero leaked traces/secrets.

> **Privacy & Hygiene Note:** Raw wire traces (`trace.jsonl`), runtime logs (`freefall.log`), OAuth/session credentials, and proprietary StarCraft II game binaries are intentionally excluded from this repository.

## Offline Verification

```sh
direnv exec . just check
```
