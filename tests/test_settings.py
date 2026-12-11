"""Priority of VIVADO_HOME: argument, environment variable, project file, default."""

import pytest

from vivado_build_server import VivadoDocker


@pytest.fixture
def project_file(sandbox, monkeypatch):
    monkeypatch.delenv("VIVADO_HOME")
    folder = sandbox.root / "from_project_file"
    (sandbox.project / "vivado.config.sh").write_text(f'VIVADO_HOME="{folder}"\n')
    return folder


def test_default(sandbox, monkeypatch):
    monkeypatch.delenv("VIVADO_HOME")

    assert VivadoDocker().home == sandbox.root / "vivado-on-silicon-mac-main"


def test_project_file_is_found_from_a_subfolder(sandbox, project_file, monkeypatch):
    monkeypatch.chdir(sandbox.design)

    sandbox.ok("submit", "a", ".", "NET", cwd=sandbox.design)

    assert (project_file / "jobs" / "a").exists()
    assert VivadoDocker().home == project_file


def test_environment_beats_project_file(sandbox, project_file, monkeypatch):
    monkeypatch.setenv("VIVADO_HOME", str(sandbox.home))

    sandbox.ok("submit", "a", "design", "NET")

    assert (sandbox.jobs / "a").exists()
    assert VivadoDocker().home == sandbox.home


def test_argument_beats_everything(sandbox, project_file):
    assert VivadoDocker(home=sandbox.home).home == sandbox.home


def test_init(sandbox):
    sandbox.ok("init")
    second = sandbox.run("init")

    assert "VIVADO_HOME=" in (sandbox.project / "vivado.config.sh").read_text()
    assert second.returncode != 0
