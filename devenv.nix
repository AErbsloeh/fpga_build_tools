{
  pkgs,
  inputs,
  ...
}: let
  unstablePkgs = import inputs.nixpkgs-unstable {system = pkgs.stdenv.system;};
  uv_bin = "${unstablePkgs.uv}/bin/uv";
  uv_run = "${uv_bin} run --active";
  alej_run = "${pkgs.alejandra}/bin/alejandra --exclude ./.devenv --exclude ./.devenv.flake.nix";
  shellcheck_run = "${pkgs.shellcheck}/bin/shellcheck";
in {
  packages = [
    pkgs.alejandra # nix formatter
    pkgs.shellcheck
  ];

  languages.nix.enable = true;
  languages.python = {
    enable = true;
    package = pkgs.python312;
    uv.enable = true;
    uv.package = unstablePkgs.uv;
  };

  scripts = {
    run_all_checks.exec = "devenv tasks run check:all --mode before";
    fix_all.exec = ''
      ${uv_run} ruff format
      ${uv_run} ruff check --fix
      ${alej_run} .
    '';
  };

  tasks = {
    "check:python-lint".exec = "${uv_run} ruff check";
    "check:formatting".exec = "${uv_run} ruff format --check";
    "check:shell-lint".exec = "${shellcheck_run} --severity=warning src/vivado_build_server/scripts/*.sh";
    "check:nix-lint".exec = "${alej_run} -c .";
    "check:tests" = {
      showOutput = true;
      exec = "${uv_run} pytest";
    };
    "package:build".exec = "${uv_bin} build";

    "check:code-lint".after = [
      "check:python-lint"
      "check:formatting"
      "check:shell-lint"
      "check:nix-lint"
    ];
    "check:all".after = [
      "check:code-lint"
      "check:tests"
      "package:build"
    ];
  };
}
