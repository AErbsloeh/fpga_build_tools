"""Templates of the open source tool chain. make only runs dry (-n), no FPGA tool is needed."""

import subprocess
from pathlib import Path

import pytest

from fpga_build_tools import copy_oss_cad_scripts, set_makefile_target
from fpga_build_tools.cli import oss_jobs
from fpga_build_tools.oss_cad import TEMPLATE_DIR

SCRIPTS = (
    "config.mk",
    "config_verilog_amd.mk",
    "config_verilog_ccgm1a1.mk",
    "config_verilog_up5k.mk",
)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text("[project]\n")
    (tmp_path / "designs").mkdir()
    (tmp_path / "designs" / "top.v").write_text("module TOP_MODULE; endmodule\n")
    (tmp_path / "designs" / "io.xdc").write_text("")
    return tmp_path


def make(project: Path, *arguments: str):
    return subprocess.run(
        ["make", "-C", str(project), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def test_copy(project):
    hints = copy_oss_cad_scripts(project)

    assert hints == []
    assert sorted(f.name for f in (project / "scripts").iterdir()) == list(SCRIPTS)
    for name in ("Makefile", "fpga.nix", "devenv.nix", "devenv.yaml"):
        assert (project / name).exists()


def test_copy_again_keeps_settings_and_updates_scripts(project):
    copy_oss_cad_scripts(project)
    (project / "Makefile").write_text("TOP = MINE\ninclude scripts/config.mk\n")
    (project / "scripts" / "config.mk").write_text("old\n")

    copy_oss_cad_scripts(project)

    assert "TOP = MINE" in (project / "Makefile").read_text()
    assert (project / "scripts" / "config.mk").read_text() != "old\n"


def test_hints_for_existing_devenv_files(project):
    (project / "devenv.nix").write_text("{...}: {}\n")
    (project / "devenv.yaml").write_text("inputs: {}\n")

    hints = copy_oss_cad_scripts(project)

    assert [hint.split(":")[0] for hint in hints] == ["devenv.nix", "devenv.yaml"]
    assert (project / "devenv.nix").read_text() == "{...}: {}\n"


def test_command_uses_the_project_folder(project, monkeypatch, capsys):
    monkeypatch.chdir(project / "designs")

    oss_jobs(["init"])

    assert (project / "fpga.nix").exists()
    assert str(project.resolve()) in capsys.readouterr().out


@pytest.mark.parametrize(
    ("device", "package", "tools"),
    [
        ("UP5K", "sg48", ("synth_ice40", "nextpnr-ice40", "icepack")),
        ("CCGM1A1", "", ("synth_gatemate", "nextpnr-himbaechel", "gmpack")),
        ("AMD", "xc7s50ftgb196-1", ("synth_xilinx", "nextpnr-xilinx")),
    ],
)
def test_make_dry_run(project, device, package, tools):
    copy_oss_cad_scripts(project)

    result = make(project, "-n", "bitstream", f"DEVICE={device}", f"PACKAGE={package}")

    assert result.returncode == 0, result.stderr
    for tool in tools:
        assert tool in result.stdout
    assert "build/TOP_MODULE_util_impl.rpt" in result.stdout
    assert "-noautowire" in result.stdout
    assert "TOP_MODULE_timing.rpt" in result.stdout


def test_make_rejects_an_unknown_device(project):
    copy_oss_cad_scripts(project)

    result = make(project, "-n", "bitstream", "DEVICE=FOO")

    assert result.returncode != 0
    assert "Unsupported device" in result.stderr


def test_make_clean_keeps_other_results(project):
    copy_oss_cad_scripts(project)
    own = ("synth/TOP_MODULE.json", "TOP_MODULE.bin", "TOP_MODULE_timing.rpt")
    other = ("vivado/result", "oss_jobs/a/STATUS")
    for name in (*own, *other):
        file = project / "build" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("x")

    assert make(project, "clean").returncode == 0

    assert not any((project / "build" / name).exists() for name in own)
    assert all((project / "build" / name).exists() for name in other)


@pytest.mark.parametrize(
    ("device", "package", "with_dsp", "without_dsp"),
    [
        ("UP5K", "sg48", "synth_ice40 -dsp -top", "synth_ice40  -top"),
        ("CCGM1A1", "", "synth_gatemate -top TOP_MODULE  -luttree", "-nomult"),
        ("AMD", "xc7s50ftgb196-1", "synth_xilinx  -flatten", "synth_xilinx -nodsp"),
    ],
)
def test_make_dsp(project, device, package, with_dsp, without_dsp):
    copy_oss_cad_scripts(project)
    arguments = ("-n", "synthesize", f"DEVICE={device}", f"PACKAGE={package}")

    assert with_dsp in make(project, *arguments).stdout
    assert without_dsp in make(project, *arguments, "DSP=0").stdout


def test_make_uses_headers_and_memory_files(project):
    copy_oss_cad_scripts(project)
    (project / "designs" / "sub").mkdir()
    (project / "designs" / "sub" / "defines.vh").write_text("")
    (project / "designs" / "sub" / "data.mem").write_text("00\n")
    (project / "designs" / "top_tb.v").write_text("")

    result = make(project, "-n", "synthesize", "DEVICE=UP5K", "PACKAGE=sg48").stdout

    assert f"-I{project.resolve()}/designs/sub/" in result
    assert f"ln -sf {project.resolve()}/designs/sub/data.mem" in result
    assert "top_tb.v" not in result


def _get_active_settings(makefile: Path) -> list[str]:
    lines = makefile.read_text().splitlines()
    return [line for line in lines if line.startswith(("DEVICE", "PACKAGE"))]


@pytest.mark.parametrize(
    ("device", "package"),
    [
        ("UP5K", "sg48"),
        ("CCGM1A1", None),
        ("AMD", "xc7s50ftgb196-1"),
        ("AMD", "xc7a100tcsg324-1"),
        ("AMD", "xc7s15ftgb196-1"),  # not part of the template, a block is added
    ],
)
def test_set_makefile_target(tmp_path, device, package):
    makefile = tmp_path / "Makefile"
    makefile.write_text((TEMPLATE_DIR / "Makefile").read_text())

    set_makefile_target(makefile, device=device, package=package)
    first = makefile.read_text()
    set_makefile_target(makefile, device=device, package=package)

    assert makefile.read_text() == first
    expected = [f"DEVICE = {device}"] + ([f"PACKAGE = {package}"] if package else [])
    assert _get_active_settings(makefile) == expected
    assert "TOP = TOP_MODULE" in first
    assert "include scripts/config.mk" in first


def test_set_makefile_target_disables_other_settings(tmp_path):
    makefile = tmp_path / "Makefile"
    makefile.write_text("DEVICE = UP5K\nPACKAGE = sg48\nTOP = MINE\n")

    set_makefile_target(makefile, device="CCGM1A1")

    assert _get_active_settings(makefile) == ["DEVICE = CCGM1A1"]
    assert "#DEVICE = UP5K" in makefile.read_text()
    assert "TOP = MINE" in makefile.read_text()
