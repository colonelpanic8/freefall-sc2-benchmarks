"""Launch PySC2's human UI on NixOS, using the real game's RGB renderer."""
import os
from pathlib import Path
from pysc2.bin import play
from pysc2.run_configs import platforms
from pysc2.lib import renderer_human

import pygame
create_window = pygame.display.set_mode
pygame.display.set_mode = lambda size, flags, depth: create_window(size, flags | pygame.NOFRAME, depth)

engine_create = play.sc_pb.RequestCreateGame

def seeded_match(**settings):
    return engine_create(random_seed=int(os.environ.get("SC2_SEED", "71883")), **settings)

def nix_graphics(self, want_rgb=True, **opts):
    egl = Path(__file__).parent / "gl/lib/libEGL.so.1"
    return platforms.LocalBase.start(self, want_rgb=want_rgb, extra_args=["-eglpath", str(egl)], **opts)

class HumanWindow(renderer_human.RendererHuman):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, render_feature_grid=False, **kwargs)
        self._window_scale = 1.0

    def run(self, *args, **kwargs):
        return super().run(*args, max_episodes=1, **kwargs)

platforms.Linux.start = nix_graphics
play.sc_pb.RequestCreateGame = seeded_match
renderer_human.RendererHuman = HumanWindow
play.entry_point()
