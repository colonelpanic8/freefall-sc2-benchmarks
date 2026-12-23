#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
if [[ -n "${WORKSPACE_ID:-}" ]]; then
  info=$(agent-workspace-linux workspace status --id "$WORKSPACE_ID")
  jq -e '.ready and .width==1280 and .height==720' <<< "$info" >/dev/null
  export DISPLAY=$(jq -r .display <<< "$info")
  export XAUTHORITY=$(jq -r .xauthority_path <<< "$info")
  unset WAYLAND_DISPLAY SWAYSOCK HYPRLAND_INSTANCE_SIGNATURE NIRI_SOCKET
fi
export SC2PATH="$PWD/data" PYGAME_HIDE_SUPPORT_PROMPT=1
export SDL_FRAMEBUFFER_ACCELERATION=0 SDL_RENDER_DRIVER=software
export SDL_VIDEO_WINDOW_POS=0,0 SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy
export EGL_PLATFORM=surfaceless
export LD_LIBRARY_PATH="$PWD/gl/lib:/run/opengl-driver/lib:${LD_LIBRARY_PATH:-}"
export __EGL_VENDOR_LIBRARY_DIRS=/run/opengl-driver/share/glvnd/egl_vendor.d
exec .venv/bin/python -u start.py --map Simple64 --user_name Commander --user_race terran --bot_race terran --difficulty "${SC2_DIFFICULTY:-very_easy}" --bot_build macro --rgb_screen_size 960,540 --rgb_minimap_size 192 --feature_screen_size 0 --feature_minimap_size 0 --step_mul 2 --fps 11.2 "$@"
