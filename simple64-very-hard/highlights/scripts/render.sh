#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
game="${SC2_HOME:-$HOME/.local/share/freefall/starcraft}"
unset DISPLAY WAYLAND_DISPLAY SWAYSOCK HYPRLAND_INSTANCE_SIGNATURE NIRI_SOCKET
export SC2PATH="$game/data" PYGAME_HIDE_SUPPORT_PROMPT=1
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy EGL_PLATFORM=surfaceless
export LD_LIBRARY_PATH="$game/gl/lib:/run/opengl-driver/lib:${LD_LIBRARY_PATH:-}"
export __EGL_VENDOR_LIBRARY_DIRS=/run/opengl-driver/share/glvnd/egl_vendor.d
exec nice -n 10 "$game/.venv/bin/python" -u render_replay.py "$1" ../tandem/game.SC2Replay
