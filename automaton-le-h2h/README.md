# Automaton LE Head-to-Head Series (`Tandem Astra` vs. `Solo Skydive`)

A 4-game head-to-head StarCraft II Terran-vs-Terran series on **Automaton LE** testing whether a live continuous strategic parent (`freefall --planner --planner-mode continuous`) beats the exact same ultrafast screen-control operator (`freefall --reasoning-effort none`) running solo with an independent pre-game strategy.

![Game 4 curves and series summary](charts/game4_and_series.png)

## Experimental Setup

- **Map:** `Melee/AutomatonLE.SC2Map` (standard 2-player ladder map, `step_mul=2`, `fps=11.2`, `22.4` game loops/s).
- **Symmetric controls:** Two isolated 1280×720 hidden X11 workspaces on the same host connected over local loopback via [scripts/start_mp.py](scripts/start_mp.py). Both players see identical `960×540` screen + `192×192` minimap PySC2 RGB frames and use mouse and keyboard only. Both Freefall instances run `--reasoning-effort none --fps 10 --no-mic`.
- **Synchronized start:** Frame 0 stays frozen until both Freefall sessions emit `session.created`, then [scripts/run_h2h.sh](scripts/run_h2h.sh) touches `go.flag` to release both players simultaneously.
- **Blind strategic preparation:** Before Game 1 and again before Game 4 (using the prior match's replay dossier), **Claude Fable 5.2** wrote Solo Skydive's pre-game plan and **GPT-6.3 Astra** wrote Tandem's pre-game planner brief independently, blind to each other's choices.
- **Live coaching:** During play, Solo Skydive runs with `--no-planner`. Tandem runs `--planner --planner-mode continuous --planner-tools limited --planner-interval 10`, with Astra reviewing screenshots + Skydive `[To Planner]` reports and updating a rolling 2–4 item action queue without pausing Skydive.

---

## Match-by-Match Breakdown

### Game 1 — [game-1/](game-1/) (`15:00`, Tandem Wins)

- **Plans:** Solo [Tank Hammer (900w)](plans/fable_solo_plan_v1.md) vs. Tandem [Blue Gate](plans/astra_tandem_plan_v1.md)
- **Result:** Tandem `78` vs `4` supply · `33` vs `0` SCVs · `2,925` vs `325` army · `8,950` vs `2,025` resources destroyed
- **Takeaway:** Fable's 900-word multi-base Siege Tank plan was too complex for a coachless `--reasoning-effort none` operator to hold together under pressure, while Astra kept Tandem expanding and sieging cleanly. Also surfaced the `[To Planner]` desktop overlay stacking bug (fixed in `freefall` `28a9c9e`).
- **Artifacts:** [match.SC2Replay](game-1/match.SC2Replay) · [metrics.json](game-1/metrics.json) · [conversation.txt](game-1/tandem/conversation.txt) · [h2h_chart.html](game-1/h2h_chart.html)

### Game 2 — [game-2-aborted-planner-bug/](game-2-aborted-planner-bug/) (`15:00`, Invalid — Planner Bug)

- **Plans:** Solo [Gasless Marine Flood (234w)](plans/fable_solo_plan_v2.md) vs. Tandem [Blue Gate](plans/astra_tandem_plan_v1.md)
- **Result:** Included for transparency. Verified that `28a9c9e` completely eliminated overlay stacking, but at `5:05` Astra emitted a queue item >160 characters, triggering a hard planner pause that froze Tandem for the rest of the match (`41.2` APM vs Solo's `178.1`). Fixed in `freefall` `b76a8d1` (`MAX_ITEM=240` + 3-strike continuous retry without dropping the active plan).
- **Artifacts:** [match.SC2Replay](game-2-aborted-planner-bug/match.SC2Replay) · [metrics.json](game-2-aborted-planner-bug/metrics.json) · [conversation.txt](game-2-aborted-planner-bug/tandem/conversation.txt) · [h2h_chart.html](game-2-aborted-planner-bug/h2h_chart.html)

### Game 3 — [game-3/](game-3/) (`15:00`, Tandem Comeback Win)

- **Plans:** Clean rematch of Solo [Gasless Marine Flood (234w)](plans/fable_solo_plan_v2.md) vs. Tandem [Blue Gate](plans/astra_tandem_plan_v1.md)
- **Result:** Tandem `66` vs `32` supply · `19` vs `14` SCVs · `3,475` vs `800` army · `4,650` vs `4,150` resources destroyed · `197` vs `190` SC2 orders
- **Takeaway:** Fable's compact 234-word 1-base Marine flood worked dramatically better — Solo led at `6:00` and killed 29 Tandem SCVs early. However, Astra scanned Red's ramp, stabilized on 12 Siege Tanks, and pulled far ahead by `15:00`. Both players struggled to rally armies cleanly because Skydive's keyboard schema lacked `F1`/`F2`, motivating the symmetric `[` → `F1` / `]` → `F2` remap for Game 4.
- **Artifacts:** [match.SC2Replay](game-3/match.SC2Replay) · [metrics.json](game-3/metrics.json) · [conversation.txt](game-3/tandem/conversation.txt) · [h2h_chart.html](game-3/h2h_chart.html)

### Game 4 — [game-4/](game-4/) (`18:00`, Tandem Total Wipe — Series 3–0)

- **Plans (blind post-Game-3 replans):** Solo [Battlecruiser Rush (313w)](plans/fable_solo_plan_v3.md) vs. Tandem [Lockstep](plans/astra_tandem_plan_v2.md)
- **Result:** Tandem `137` vs `5` supply · `47` vs `5` SCVs (**0 Tandem SCVs lost**) · `6,525` vs `0` army · `11,800` vs `4,300` destroyed (**2.74× trade ratio**) · `320` vs `232` SC2 orders · `18,113` vs `3,108` score
- **Key turning points in [game-4/tandem/conversation.txt](game-4/tandem/conversation.txt):**
  - `6:49` (`409s`) — Tandem's Orbital scan reveals Red's 2 Starports.
  - `7:16` (`437s`) — Astra immediately pivots to an Engineering Bay, Viking production, and Missile Turrets beside both mineral lines.
  - `8:28–8:56` (`508s–536s`) — Two Battlecruisers raid Tandem's natural; Tandem kills one, repairs its Orbital (`709/1500 HP`), completes turrets, and loses **0 SCVs**.
  - `9:09` (`549s`) — Astra adds a **2nd Starport** and rallies focus-firing Vikings; Tandem trains **14 Vikings** total and shoots down **all 6 Red Battlecruisers**.
  - `15:48–18:00` (`948s–1083s`) — Astra coordinates Orbital scans, Viking high-ground spotting, and leapfrogging Siege Tanks up Red's northern ramp, clearing Red's main and dispatching 6 Vikings after Red's last lifted Command Center.
- **Artifacts:** [match.SC2Replay](game-4/match.SC2Replay) · [metrics.json](game-4/metrics.json) · [conversation.txt](game-4/tandem/conversation.txt) · [h2h_chart.html](game-4/h2h_chart.html)

| Mid-game BC raid (`8:30`) — Tandem defending natural | Final push (`17:58`) — Tandem clearing Red's main |
| --- | --- |
| ![Tandem defending BC raid](game-4/screenshots/tandem_snap_510.png) | ![Tandem final push](game-4/screenshots/tandem_snap_1080.png) |

---

## Reproducing Locally

Requirements: Linux StarCraft II 4.10 + PySC2 virtualenv (`$SC2_HOME`), `agent-workspace-linux`, a compiled `freefall` release binary (`$FREEFALL_BIN`), and active Codex/Skydive credentials.

```sh
SC2_MAX_MINUTES=18 \
SOLO_PLAN_FILE=plans/fable_solo_plan_v3.md \
TANDEM_PLAN_FILE=plans/astra_tandem_plan_v2.md \
  ./scripts/run_h2h.sh my-rematch
```

To re-analyze a completed match directory offline:

```sh
"$SC2_HOME/.venv/bin/python" ./scripts/analyze_h2h.py ./my-rematch
```
