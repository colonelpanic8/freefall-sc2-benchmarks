"""Save the original player camera from a completed local replay. No input or live games."""

import os
import runpy
import subprocess
import sys
from pathlib import Path

from pysc2.bin import play
from pysc2.lib import renderer_human
from pysc2.run_configs import platforms

game = Path(os.environ["SC2PATH"]).parent
target = Path(sys.argv[1]).resolve()
replay = Path(sys.argv[2]).resolve(strict=True)
assert replay.suffix == ".SC2Replay"
assert not target.exists()


def local_graphics(self, want_rgb=True, **opts):
    egl = game / "gl/lib/libEGL.so.1"
    return platforms.LocalBase.start(
        self, want_rgb=want_rgb, extra_args=["-eglpath", str(egl)], **opts
    )


class SaveFrames(renderer_human.RendererHuman):
    def __init__(self, fps, step_mul, **kwargs):
        self._fps = fps
        self._step_mul = step_mul
        self.encoder = None
        self.minimap = None
        self.frame_count = 0

    def init(self, *_):
        self.encoder = subprocess.Popen(
            [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1280x720",
                "-r",
                f"112/{5 * self._step_mul}",
                "-i",
                "pipe:0",
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "16",
                "-pix_fmt",
                "yuv420p",
                "-threads",
                "3",
                "-movflags",
                "+faststart",
                "-map_metadata",
                "-1",
                str(target),
            ],
            stdin=subprocess.PIPE,
        )
        self.sidecar = target.with_suffix(".frames").open("w")
        self.minimap = subprocess.Popen(
            [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "160x160",
                "-r",
                f"112/{5 * self._step_mul}",
                "-i",
                "pipe:0",
                "-an",
                "-c:v",
                "libx264",
                "-crf",
                "14",
                "-pix_fmt",
                "yuv420p",
                "-threads",
                "1",
                "-movflags",
                "+faststart",
                "-map_metadata",
                "-1",
                str(target.with_suffix(".minimap.mp4")),
            ],
            stdin=subprocess.PIPE,
        )

    def render(self, obs):
        rgb = obs.observation.render_data
        img = rgb.map
        if not img.data:
            return
        assert img.size.x == 1280 and img.size.y == 720 and img.bits_per_pixel == 24
        self.encoder.stdin.write(img.data)
        assert len(rgb.minimap.data) == 160 * 160 * 3
        self.minimap.stdin.write(rgb.minimap.data)
        print(self.frame_count, obs.observation.game_loop, file=self.sidecar)
        self.frame_count += 1
        if self.frame_count % 560 == 0:
            print("Frames exported", self.frame_count, flush=True)

    def get_actions(self, *_):
        return renderer_human.ActionCmd.STEP

    def close(self):
        if self.encoder:
            self.sidecar.close()
            self.encoder.stdin.close()
            self.minimap.stdin.close()
            if self.minimap.wait() != 0:
                raise RuntimeError("Minimap encoding failed")
            if self.encoder.wait() != 0:
                raise RuntimeError("Replay encoding failed")
            print("Frames exported", self.frame_count, flush=True)
            self.encoder = None


platforms.Linux.start = local_graphics
renderer_human.RendererHuman = SaveFrames
if not hasattr(play.replay, "get_replay_version"):
    utility = Path(renderer_human.__file__).with_name("replay.py")
    play.replay.get_replay_version = runpy.run_path(str(utility))["get_replay_version"]
sys.argv = [
    sys.argv[0],
    "--replay",
    str(replay),
    "--observed_player",
    "1",
    "--nosave_replay",
    "--rgb_screen_size",
    "1280,720",
    "--rgb_minimap_size",
    "160",
    "--feature_screen_size",
    "0",
    "--feature_minimap_size",
    "0",
    "--step_mul",
    os.getenv("STEP", "1"),
    "--fps",
    "38",
    "--max_game_steps",
    os.getenv("LIMIT", "0"),
]
play.entry_point()
