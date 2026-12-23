# Launcher

Runs StarCraft II 4.10 on NixOS through PySC2's human viewer, in a 1280×720 window.

- `sc2.nix` builds the headless Linux engine from nixpkgs. Building it accepts Blizzard's license. The engine and maps are not in this repository.
- `play.sh` starts a single-player match in the current display, or in a private one when `WORKSPACE_ID` is set.
- `start.py` patches PySC2 for the Nix graphics libraries, a fixed seed and a borderless window.

`play.sh` expects these files in one directory (`$SC2_HOME`) with `.venv` (PySC2), `gl` (a link to libglvnd) and `data` (the game data). Two-player matches use [start_mp.py](../automaton-le-h2h/scripts/start_mp.py) instead.
