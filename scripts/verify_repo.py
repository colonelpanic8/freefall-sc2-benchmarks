#!/usr/bin/env python3
"""Offline integrity and hygiene checks for freefall-sc2-benchmarks."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_FILENAMES = {
    "trace.jsonl",
    "freefall.log",
    "ui.jsonl",
    "auth.json",
    "credentials.json",
    "hosts.yml",
}

SECRET_PATTERNS = [
    re.compile(r"gh[opusr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----"),
    re.compile(r"/home/imalison/"),
]

TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".json",
    ".py",
    ".sh",
    ".html",
    ".nix",
    ".yml",
    ".yaml",
    ".toml",
    ".patch",
    ".template",
    ".ass",
}

MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)#]+)(?:#[^)]*)?\)")


def iter_repo_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if (
            ".git" in path.parts
            or ".direnv" in path.parts
            or "__pycache__" in path.parts
        ):
            continue
        if path.is_file():
            files.append(path)
    return sorted(files)


def main() -> int:
    errors: list[str] = []
    files = iter_repo_files(ROOT)

    for path in files:
        rel = path.relative_to(ROOT)
        if path.name in FORBIDDEN_FILENAMES:
            errors.append(f"Forbidden raw/private file present: {rel}")

        if path.suffix == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Invalid JSON in {rel}: {exc}")

        if path.suffix in TEXT_EXTENSIONS:
            text = path.read_text(encoding="utf-8", errors="replace")
            for pat in SECRET_PATTERNS:
                if rel == Path("scripts/verify_repo.py"):
                    continue
                if pat.search(text):
                    errors.append(f"Forbidden pattern {pat.pattern!r} matched in {rel}")

            if path.suffix == ".md":
                for match in MD_LINK_RE.finditer(text):
                    target = match.group(1).strip()
                    if not target or target.startswith(
                        ("http://", "https://", "mailto:")
                    ):
                        continue
                    resolved = (path.parent / target).resolve()
                    if not resolved.exists():
                        errors.append(f"Broken relative link in {rel}: {target}")

    required_replays = [
        ROOT / "simple64-very-hard/tandem/game.SC2Replay",
        ROOT / "simple64-very-hard/solo/game.SC2Replay",
        ROOT / "simple64-very-hard/sol-ultrafast/game.SC2Replay",
        ROOT / "automaton-le-h2h/game-1/match.SC2Replay",
        ROOT / "automaton-le-h2h/game-2-aborted-planner-bug/match.SC2Replay",
        ROOT / "automaton-le-h2h/game-3/match.SC2Replay",
        ROOT / "automaton-le-h2h/game-4/match.SC2Replay",
        ROOT
        / "automaton-le-planner-experiments/exp1-continuous-vs-priorities/match.SC2Replay",
        ROOT / "automaton-le-planner-experiments/exp2-sol-vs-astra/match.SC2Replay",
        ROOT
        / "automaton-le-planner-experiments/exp3a-reminders-v1-blue/match.SC2Replay",
        ROOT
        / "automaton-le-planner-experiments/exp3b-reminders-v1-red/match.SC2Replay",
        ROOT
        / "automaton-le-planner-experiments/exp4a-reminders-v2-blue/match.SC2Replay",
        ROOT
        / "automaton-le-planner-experiments/exp4b-reminders-v2-red/match.SC2Replay",
        ROOT / "simple64-pilot/continuous/game.SC2Replay",
        ROOT / "simple64-pilot/insane/tandem/game.SC2Replay",
        ROOT / "simple64-pilot/solo/game.SC2Replay",
        ROOT / "simple64-pilot/solo2/game.SC2Replay",
        ROOT / "simple64-pilot/tandem/game.SC2Replay",
    ]
    for replay in required_replays:
        if not replay.is_file() or replay.stat().st_size < 1024:
            errors.append(f"Missing or empty replay: {replay.relative_to(ROOT)}")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(
        f"OK: verified {len(files)} files, {len(required_replays)} replays, zero leaks or broken links."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
