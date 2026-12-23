let
  pkgs = import (builtins.getFlake "nixpkgs").outPath {
    config = {
      allowUnfree = true;
      sc2-headless.accept_license = true;
    };
  };
in pkgs.sc2-headless
