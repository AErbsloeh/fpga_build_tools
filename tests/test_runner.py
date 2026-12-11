"""start, stop and the runner."""


def test_runner_works_the_jobs(sandbox):
    sandbox.ok("submit", "good", "design", "NET", "--option", "STOP=synth")
    sandbox.ok("submit", "bad", "design", "FAIL")

    sandbox.ok("start")

    sandbox.wait_for("good", "done")
    sandbox.wait_for("bad", "failed with exit code 3")
    out = sandbox.jobs / "good" / "out"
    assert (out / "utilization_synth.rpt").exists()
    assert "TOP=NET STOP=synth" in (out / "runner.log").read_text()


def test_start_on_an_empty_folder(sandbox):
    assert "runner started" in sandbox.ok("start")
    assert sandbox.runner_pids()


def test_start_leaves_a_running_runner_alone(sandbox):
    sandbox.ok("start")
    first = sandbox.runner_pid()

    assert "already running" in sandbox.ok("start")
    assert sandbox.runner_pid() == first


def test_restart_marks_running_jobs_as_stopped(sandbox):
    sandbox.ok("start")
    first = sandbox.runner_pid()
    job = sandbox.jobs / "a"
    job.mkdir()
    (job / "STATUS").write_text("running\n")

    sandbox.ok("start", "--restart")

    assert sandbox.status_of("a") == "stopped"
    assert sandbox.runner_pid() != first


def test_start_reports_a_runner_of_another_folder(sandbox):
    sandbox.ok("start")
    other = sandbox.root / "other"
    other.mkdir()

    result = sandbox.run("start", VIVADO_HOME=str(other))

    assert result.returncode == 1
    assert "does not report" in result.stdout


def test_start_without_the_folder(sandbox):
    result = sandbox.run("start", VIVADO_HOME=str(sandbox.root / "nothing"))

    assert result.returncode == 1
    assert "does not exist" in result.stdout
