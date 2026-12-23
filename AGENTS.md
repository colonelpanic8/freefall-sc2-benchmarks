# freefall-sc2-benchmarks

Curated StarCraft II benchmark results, replays, transcripts, strategy plans, and
reproducible harness scripts evaluating `freefall`'s continuous strategic planner
("Tandem") against solo ultrafast operators ("Solo Skydive" and "Sol ultrafast").

## Repository structure

- `README.md` — High-level results, visual summaries, and methodology across both suites.
- `simple64-very-hard/` — Suite 1: 1v1 vs. StarCraft II's built-in Very Hard AI on Simple64
  (identical seed `2334553490`, shared prepared opening), plus analysis scripts and the
  8:55 Tandem victory highlight clip (`highlights/very-hard-win.mp4`).
- `automaton-le-h2h/` — Suite 2: Direct head-to-head series on Automaton LE (Tandem Astra
  vs. Solo Skydive, both `--reasoning-effort none`) across Games 1–4, with blind pre-game
  strategy plans (`plans/`), 2-player loopback harness scripts (`scripts/`), replays,
  metrics, transcripts, screenshots, and standalone HTML/PNG charts.
- `automaton-le-planner-experiments/` — Suite 3: planner-vs-planner matches on Automaton LE comparing
  modes, models and `freefall` builds, with the build-vs-build harness.
- `simple64-pilot/` — Early Very Easy and Insane runs. Not a ranking.
- `launcher/` — NixOS launcher for the engine. `patches/` — unmerged experimental `freefall` source.
- `scripts/verify_repo.py` — Offline integrity, link, and secret/hygiene validator.
- `flake.nix`, `.envrc`, `justfile` — Nix development shell and verification recipes.

## Invariants

- Never commit raw `trace.jsonl`, `freefall.log`, OAuth/session credentials, bearer tokens,
  local host paths (`/home/...`), or proprietary StarCraft II game binaries/archives.
- Keep `metrics.json`, `.SC2Replay`, and sanitized `conversation.txt` transcripts faithful
  to the recorded matches. Do not fabricate or alter recorded replay numbers.
- Keep `just check` fast, offline, and credential-free.

## Running checks

```sh
direnv exec . just check
```
