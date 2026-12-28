"""
Open source FPGA tools (openXC7 and OSS CAD Suite) as alternative to Vivado.

The templates are copied into a project, the build runs there with make in the devenv shell.

    oss-jobs init           # or in Python: copy_oss_cad_scripts()
    devenv shell
    make bitstream
"""

import re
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


_PATTERN_SETTING = re.compile(r"^#?\s*(DEVICE|PACKAGE)\s*=\s*(\S*)")
_PATTERN_HEADER = "# --- Settings for"


def _get_name_of_setting(line: str) -> str | None:
    match = _PATTERN_SETTING.match(line)
    return match.group(1) if match else None


def set_makefile_target(
    path2makefile: Path, device: str, package: str | None = None
) -> None:
    """Selects the target device in the Makefile: the settings block of the device is activated (uncommented),
    the DEVICE/PACKAGE lines of all other blocks are commented out. If the Makefile has no block for the device,
    a new block is inserted. All other lines of the Makefile (e.g. TOP, FREQ) stay untouched
    :param path2makefile:   Path to the Makefile
    :param device:          Value of DEVICE (e.g. UP5K, AMD, CCGM1A1)
    :param package:         Value of PACKAGE (e.g. sg48), None if the device has no package
    :return:                None
    """
    lines = path2makefile.read_text().splitlines()
    idx_settings = [
        idx for idx, line in enumerate(lines) if _PATTERN_SETTING.match(line)
    ]

    blocks: list[list[int]] = []
    for idx, line in enumerate(lines):
        if line.startswith(_PATTERN_HEADER):
            block = []
            for idx_next in range(idx + 1, len(lines)):
                if not _PATTERN_SETTING.match(lines[idx_next]):
                    break
                block.append(idx_next)
            part: list[int] = []
            for idx_block in block:
                if _get_name_of_setting(lines[idx_block]) == "DEVICE" and part:
                    blocks.append(part)
                    part = []
                part.append(idx_block)
            if part:
                blocks.append(part)

    idx_active: set[int] = set()
    for block in blocks:
        values = {
            m.group(1): m.group(2)
            for m in (_PATTERN_SETTING.match(lines[idx]) for idx in block)
            if m
        }
        if values.get("DEVICE") == device and values.get("PACKAGE") == package:
            idx_active = set(block)
            break

    lines_new = []
    for idx, line in enumerate(lines):
        if idx in idx_settings:
            setting = line.lstrip("#").strip()
            lines_new.append(setting if idx in idx_active else f"#{setting}")
        else:
            lines_new.append(line)

    if not idx_active:
        block_new = [f"{_PATTERN_HEADER} {device}", f"DEVICE = {device}"]
        if package is not None:
            block_new.append(f"PACKAGE = {package}")
        if blocks:
            position = blocks[0][0] - 1
        elif idx_settings:
            position = idx_settings[0]
        else:
            position = 0
        lines_new[position:position] = block_new

    path2makefile.write_text("\n".join(lines_new) + "\n")


def _hints(dst: Path) -> list[str]:
    """Checks if existing files of the project use the copied files."""
    needed = (
        ("devenv.nix", r"fpga\.nix|readDir", "add 'imports = [./fpga.nix];'"),
        ("devenv.yaml", "openxc7", "add the inputs 'openxc7' and 'nixpkgs-unstable'"),
        ("Makefile", r"scripts/config\.mk", "include 'scripts/config.mk'"),
    )
    return [
        f"{name}: {hint} (see {TEMPLATE_DIR / name})"
        for name, keyword, hint in needed
        if not re.search(keyword, (dst / name).read_text())
    ]


def init(dest: str | None = None) -> None:
    """The command oss-jobs init."""
    dst = Path(dest) if dest else get_path_to_project()
    hints = copy_oss_cad_scripts(dst)
    print(f"copied the OSS CAD files to {dst}")
    for hint in hints:
        print(f"to do - {hint}")
