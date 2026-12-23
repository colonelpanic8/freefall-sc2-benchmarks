set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# Format Nix and Python files
fmt:
    alejandra flake.nix
    ruff format scripts/

# Check formatting without modifying files
fmt-check:
    alejandra --check flake.nix
    ruff format --check scripts/

# Lint shell and Python scripts
lint:
    ruff check scripts/
    shellcheck -S warning automaton-le-h2h/scripts/run_h2h.sh automaton-le-planner-experiments/scripts/*.sh

# Validate benchmark JSON, transcripts, links, and hygiene (no secrets or raw traces)
verify:
    python3 scripts/verify_repo.py

# Run all offline checks
check: fmt-check lint verify
