"""Templates of the open source tool chain. make only runs dry (-n), no FPGA tool is needed."""

import subprocess
from pathlib import Path

import pytest

from vivado_build_server import copy_oss_cad_scripts
from vivado_build_server.oss_cad import main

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

    main(["init"])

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
    assert "build/oss_cad" in result.stdout
    assert "TOP_MODULE_timing.rpt" in result.stdout


def test_make_rejects_an_unknown_device(project):
    copy_oss_cad_scripts(project)

    result = make(project, "-n", "bitstream", "DEVICE=FOO")

    assert result.returncode != 0
    assert "Unsupported device" in result.stderr


def test_make_clean_keeps_other_results(project):
    copy_oss_cad_scripts(project)
    for folder in ("oss_cad", "vivado"):
        (project / "build" / folder).mkdir(parents=True)
        (project / "build" / folder / "result").write_text("x")

    assert make(project, "clean").returncode == 0

    assert not (project / "build" / "oss_cad" / "result").exists()
    assert (project / "build" / "vivado" / "result").exists()
