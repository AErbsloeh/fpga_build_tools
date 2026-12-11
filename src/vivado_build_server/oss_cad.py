"""
Open source FPGA tools (openXC7 and OSS CAD Suite) as alternative to Vivado.

The templates are copied into a project, the build runs there with make in the devenv shell.

    oss-cad init            # or in Python: copy_oss_cad_scripts()
    devenv shell
    make bitstream
"""

import argparse
from pathlib import Path
from shutil import copyfile

from .client import get_path_to_project

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates" / "oss_cad"
MAIN_FILES = ("Makefile", "fpga.nix", "devenv.nix", "devenv.yaml")


def copy_oss_cad_scripts(dst: str | Path | None = None) -> list[str]:
    """Copies the build scripts and the devenv files into a project.

    The scripts (scripts/*.mk) are updated every time. The main files (Makefile, fpga.nix,
    devenv.nix, devenv.yaml) are only copied if they do not exist, so settings are kept.

    :param dst: Folder of the project, default: the folder with the pyproject.toml
    :return:    Hints for existing files which have to be changed by hand
    """
    dst = Path(dst) if dst is not None else get_path_to_project()
    (dst / "scripts").mkdir(parents=True, exist_ok=True)

    for file in TEMPLATE_DIR.glob("*.mk"):
        copyfile(file, dst / "scripts" / file.name)
    for name in MAIN_FILES:
        if not (dst / name).exists():
            copyfile(TEMPLATE_DIR / name, dst / name)

    return _hints(dst)


def _hints(dst: Path) -> list[str]:
    """Checks if existing files of the project use the copied files."""
    needed = (
        ("devenv.nix", "fpga.nix", "add 'imports = [./fpga.nix];'"),
        ("devenv.yaml", "openxc7", "add the inputs 'openxc7' and 'nixpkgs-unstable'"),
        ("Makefile", "scripts/config.mk", "include 'scripts/config.mk'"),
    )
    return [
        f"{name}: {hint} (see {TEMPLATE_DIR / name})"
        for name, keyword, hint in needed
        if keyword not in (dst / name).read_text()
    ]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="oss-cad", description="Build with the open source FPGA tools"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="copy build scripts and devenv files")
    init.add_argument(
        "dest", nargs="?", help="folder of the project (default: with pyproject.toml)"
    )
    args = parser.parse_args(argv)

    dst = Path(args.dest) if args.dest else get_path_to_project()
    hints = copy_oss_cad_scripts(dst)
    print(f"copied the OSS CAD files to {dst}")
    for hint in hints:
        print(f"to do - {hint}")
