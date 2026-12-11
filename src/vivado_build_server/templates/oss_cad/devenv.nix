# devenv of a project which builds with the open source tools, they are all defined in fpga.nix
{
  pkgs,
  inputs,
  ...
}: let
  pkgs-unstable = import inputs.nixpkgs-unstable {system = pkgs.stdenv.system;};
in {
  imports = [./fpga.nix];

  cachix.enable = false;
  languages.python = {
    enable = true;
    uv = {
      enable = true;
      package = pkgs-unstable.uv;
    };
  };
}
