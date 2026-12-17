#!/usr/bin/env python3
"""Two-player loopback StarCraft II PySC2 human viewer for head-to-head agent matches."""
import argparse
import os
import sys
import time
from pathlib import Path

from absl import flags
flags.FLAGS(["start_mp.py"])

import pygame
from pysc2 import run_configs
from pysc2.env import sc2_env
from pysc2.lib import point, renderer_human, stopwatch
from pysc2.run_configs import platforms
from s2clientprotocol import sc2api_pb2 as sc_pb

# Frameless 1280x720 window at (0,0) so Freefall sees the exact game pixels.
_orig_set_mode = pygame.display.set_mode
pygame.display.set_mode = lambda size, flags_arg, depth: _orig_set_mode(
    size, flags_arg | pygame.NOFRAME, depth
)

SC2_HOME = Path(os.environ.get("SC2_HOME", str(Path.home() / ".local/share/freefall/starcraft")))


def _nix_graphics(self, want_rgb=True, **opts):
    egl = SC2_HOME / "gl/lib/libEGL.so.1"
    return platforms.LocalBase.start(
        self, want_rgb=want_rgb, extra_args=["-eglpath", str(egl)], **opts
    )


platforms.Linux.start = _nix_graphics

BLOCKED_KEYS = {
    pygame.K_PAUSE,
    pygame.K_F4,
    pygame.K_F5,
    pygame.K_F8,
    pygame.K_F9,
    pygame.K_F10,
    pygame.K_F11,
    pygame.K_F12,
    pygame.K_SLASH,
    pygame.K_QUESTION,
}


class MatchWindow(renderer_human.RendererHuman):
    def __init__(self, ready_file: Path, go_file: Path, stop_file: Path, replay_out: Path, **kwargs):
        super().__init__(render_feature_grid=False, **kwargs)
        self._window_scale = 1.0
        self._ready_file = ready_file
        self._go_file = go_file
        self._stop_file = stop_file
        self._replay_out = replay_out

    def _save_to_path(self, controller):
        if not self._replay_out:
            return
        try:
            data = controller.save_replay()
            self._replay_out.parent.mkdir(parents=True, exist_ok=True)
            self._replay_out.write_bytes(data)
            print(f"Wrote replay to: {self._replay_out}", flush=True)
        except Exception as exc:
            print(f"Replay save failed: {exc}", flush=True)

    def _pump_blocked_events(self):
        # Strip viewer-control meta keys so neither agent can pause/quit/zoom/open help.
        # Remap '[' -> F1 (select idle worker) and ']' -> F2 (select all army) since Skydive
        # lacks F-key support in its keyboard schema.
        kept = []
        for ev in pygame.event.get():
            if ev.type == pygame.KEYDOWN:
                mods = pygame.key.get_mods()
                if ev.key in BLOCKED_KEYS:
                    continue
                if (mods & pygame.KMOD_CTRL) and ev.key in (
                    pygame.K_PLUS,
                    pygame.K_EQUALS,
                    pygame.K_MINUS,
                    pygame.K_UNDERSCORE,
                    pygame.K_PAGEUP,
                    pygame.K_PAGEDOWN,
                ):
                    continue
                if ev.key == pygame.K_LEFTBRACKET:
                    ev = pygame.event.Event(
                        pygame.KEYDOWN, {"key": pygame.K_F1, "mod": ev.mod, "unicode": ""}
                    )
                elif ev.key == pygame.K_RIGHTBRACKET:
                    ev = pygame.event.Event(
                        pygame.KEYDOWN, {"key": pygame.K_F2, "mod": ev.mod, "unicode": ""}
                    )
            kept.append(ev)
        for ev in kept:
            pygame.event.post(ev)

    def run_match(self, run_config, controller, max_game_steps=0, save_replay=False):
        total_game_steps = 0
        start_time = time.time()
        last_result = None
        try:
            game_info = controller.game_info()
            self.init(game_info, controller.data())
            controller.step(1)
            obs = controller.observe()
            self.render(obs)
            # Report player_id and starting camera/color details.
            pid = obs.observation.player_common.player_id
            print(f"READY player_id={pid} map={game_info.map_name}", flush=True)
            self._ready_file.write_text(f"player_id={pid}\n")

            # Wait at frame 0 until orchestrator writes go_file (after both Freefall clients connect).
            while not self._go_file.exists():
                if self._stop_file.exists():
                    return
                pygame.event.pump()
                self.render(obs)
                time.sleep(0.05)

            print(f"GO player_id={pid} ts={time.time():.3f}", flush=True)
            start_time = time.time()
            while True:
                if self._stop_file.exists():
                    print(f"STOP_FILE player_id={pid} steps={total_game_steps}", flush=True)
                    break

                frame_start = time.time()
                obs = controller.observe()
                self.render(obs)

                if obs.player_result:
                    last_result = obs.player_result
                    res_str = ", ".join(
                        f"p{r.player_id}={sc_pb.Result.Name(r.result)}" for r in obs.player_result
                    )
                    print(f"MATCH_END player_id={pid} steps={total_game_steps} {res_str}", flush=True)
                    break

                self._pump_blocked_events()
                cmd = self.get_actions(run_config, controller)
                if cmd == renderer_human.ActionCmd.QUIT:
                    break

                controller.step(self._step_mul)
                total_game_steps += self._step_mul

                if max_game_steps and total_game_steps >= max_game_steps:
                    print(f"MAX_STEPS player_id={pid} steps={total_game_steps}", flush=True)
                    break

                elapsed = time.time() - frame_start
                time.sleep(max(0.0, (1.0 / self._fps) - elapsed))

            if save_replay:
                self._save_to_path(controller)
        except KeyboardInterrupt:
            if save_replay:
                self._save_to_path(controller)
        finally:
            self.close()
            dur = max(0.001, time.time() - start_time)
            print(
                f"EXIT steps={total_game_steps} wall={dur:.2f}s eff_fps={total_game_steps / dur:.2f}",
                flush=True,
            )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--role", choices=["host", "join"], required=True)
    p.add_argument("--map-file", required=True, help="Relative path under SC2PATH/Maps, e.g. Melee/AutomatonLE.SC2Map")
    p.add_argument("--player-name", required=True)
    p.add_argument("--race", default="terran")
    p.add_argument("--seed", type=int, default=71883)
    p.add_argument("--ports", required=True, help="4 comma-separated ports: srv_game,srv_base,cli_game,cli_base")
    p.add_argument("--sync-dir", required=True)
    p.add_argument("--replay-out", default="")
    p.add_argument("--fps", type=float, default=11.2)
    p.add_argument("--step-mul", type=int, default=2)
    p.add_argument("--max-game-steps", type=int, default=0)
    args = p.parse_args()

    ports = [int(x) for x in args.ports.split(",")]
    assert len(ports) == 4, "Need 4 ports"
    sync = Path(args.sync_dir)
    sync.mkdir(parents=True, exist_ok=True)
    created_file = sync / "created.flag"
    ready_file = sync / f"ready_{args.role}.flag"
    go_file = sync / "go.flag"
    stop_file = sync / "stop.flag"
    replay_out = Path(args.replay_out) if args.replay_out else None

    run_config = run_configs.get()
    interface = sc_pb.InterfaceOptions()
    interface.raw = True
    interface.raw_affects_selection = True
    interface.raw_crop_to_playable_area = True
    interface.score = True
    interface.show_cloaked = True
    interface.show_burrowed_shadows = True
    interface.show_placeholders = True
    point.Point(960, 540).assign_to(interface.render.resolution)
    point.Point(192, 192).assign_to(interface.render.minimap_resolution)

    map_full = SC2_HOME / "data/Maps" / args.map_file
    assert map_full.is_file(), f"Missing map file: {map_full}"

    join = sc_pb.RequestJoinGame(
        options=interface,
        race=sc2_env.Race[args.race],
        player_name=args.player_name,
        shared_port=0,
    )
    join.server_ports.game_port = ports[0]
    join.server_ports.base_port = ports[1]
    join.client_ports.add(game_port=ports[2], base_port=ports[3])

    with run_config.start(want_rgb=True) as controller:
        if args.role == "host":
            create = sc_pb.RequestCreateGame(
                realtime=False,
                disable_fog=False,
                random_seed=args.seed,
            )
            create.local_map.map_path = args.map_file
            create.local_map.map_data = map_full.read_bytes()
            create.player_setup.add(type=sc_pb.Participant)
            create.player_setup.add(type=sc_pb.Participant)
            controller.create_game(create)
            created_file.write_text("created\n")
            print(f"HOST_CREATED map={args.map_file} seed={args.seed}", flush=True)
        else:
            deadline = time.time() + 60.0
            while not created_file.exists():
                if time.time() > deadline:
                    raise TimeoutError("Timed out waiting for host create_game")
                time.sleep(0.1)
            print("JOIN_WAITING_HANDSHAKE", flush=True)

        controller.join_game(join)
        print(f"JOINED role={args.role} name={args.player_name}", flush=True)

        window = MatchWindow(
            ready_file=ready_file,
            go_file=go_file,
            stop_file=stop_file,
            replay_out=replay_out,
            fps=args.fps,
            step_mul=args.step_mul,
        )
        window.run_match(
            run_config,
            controller,
            max_game_steps=args.max_game_steps,
            save_replay=bool(replay_out),
        )


if __name__ == "__main__":
    main()
