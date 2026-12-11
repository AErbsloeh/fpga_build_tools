"""The Python class VivadoJobs."""

from fpga_build_tools import VivadoJobs


def test_submit_status_fetch_clear(sandbox):
    jobs = VivadoJobs()

    jobs.submit("a", "design", "NET", period=8.0, STOP="synth")
    out = sandbox.jobs / "a" / "out"
    out.mkdir()
    (out / "vivado.log").write_text("CRITICAL WARNING: [Synth 2] y\n")
    jobs.fetch("a", "reports")

    assert jobs.job_status("a") == "submitted"
    assert "STOP=synth" in (sandbox.jobs / "a" / "job.env").read_text()
    assert "a\t\tsubmitted" in jobs.status()
    assert "Synth 2" in jobs.warnings("a", critical=True)
    assert (sandbox.project / "reports" / "vivado.log").exists()
    jobs.clear("a")
    assert jobs.job_status("a") == "missing"


def test_start_and_stop(sandbox):
    jobs = VivadoJobs()

    assert jobs.start().wait(timeout=60) == 0
    first = sandbox.runner_pid()
    assert jobs.start(restart=True).wait(timeout=60) == 0
    second = sandbox.runner_pid()
    jobs.stop()

    assert first != second
    assert not sandbox.runner_pids()
