"""The Python class VivadoDocker."""

from vivado_build_server import VivadoDocker


def test_submit_status_fetch_clear(sandbox):
    docker = VivadoDocker()

    docker.submit("a", "design", "NET", period=8.0, STOP="synth")
    out = sandbox.jobs / "a" / "out"
    out.mkdir()
    (out / "vivado.log").write_text("CRITICAL WARNING: [Synth 2] y\n")
    docker.fetch("a", "reports")

    assert docker.job_status("a") == "submitted"
    assert "STOP=synth" in (sandbox.jobs / "a" / "job.env").read_text()
    assert "a\t\tsubmitted" in docker.status()
    assert "Synth 2" in docker.warnings("a", critical=True)
    assert (sandbox.project / "reports" / "vivado.log").exists()
    docker.clear("a")
    assert docker.job_status("a") == "missing"


def test_start_and_stop(sandbox):
    docker = VivadoDocker()

    assert docker.start().wait(timeout=60) == 0
    first = sandbox.runner_pid()
    assert docker.start(restart=True).wait(timeout=60) == 0
    second = sandbox.runner_pid()
    docker.stop()

    assert first != second
    assert not sandbox.runner_pids()
