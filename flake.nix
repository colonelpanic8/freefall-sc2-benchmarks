{
  description = "StarCraft II benchmark suites, replays, transcripts, and harnesses for freefall";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = {
    self,
    nixpkgs,
    flake-utils,
  }:
    flake-utils.lib.eachDefaultSystem (
      system: let
        pkgs = import nixpkgs {inherit system;};
        python = pkgs.python3;
      in {
        packages.default = pkgs.writeShellApplication {
          name = "verify-freefall-sc2-benchmarks";
          runtimeInputs = [python];
          text = ''
            exec python3 ${./scripts/verify_repo.py} "$@"
          '';
        };

        devShells.default = pkgs.mkShell {
          packages = [
            pkgs.alejandra
            pkgs.just
            python
            pkgs.ruff
            pkgs.shellcheck
          ];
        };

        formatter = pkgs.alejandra;
      }
    );
}
