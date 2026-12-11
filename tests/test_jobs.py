"""Commands which only work on the folder jobs."""


def test_help(sandbox):
    assert "submit <name> <source> <top>" in sandbox.ok("--help")


def test_submit_creates_a_job(sandbox):
    (sandbox.design / "sub").mkdir()
    (sandbox.design / "sub" / "rom.mem").write_text("0\n")
    (sandbox.design / "notes.txt").write_text("not a source\n")

    sandbox.ok("submit", "a", "design", "NET")

    job = sandbox.jobs / "a"
    assert sandbox.status_of("a") == "submitted"
    assert (job / "READY").exists()
    assert (job / "srcs" / "net.v").exists()
    assert (job / "srcs" / "sub" / "rom.mem").exists()
    assert not (job / "srcs" / "notes.txt").exists()
    assert (job / "job.env").read_text().splitlines() == [
        "TOP=NET",
        "PART=xc7s15ftgb196-2",
        "CLOCK_PERIOD=10.0",
        "MODE=ooc",
        "CLOCK_PORT=CLK_SYS",
    ]


def test_submit_options(sandbox):
    sandbox.ok(
        "submit", "a", "design", "NET", "--period", "8.0", "--option", "STOP=synth"
    )

    lines = (sandbox.jobs / "a" / "job.env").read_text().splitlines()
    assert "CLOCK_PERIOD=8.0" in lines
    assert "STOP=synth" in lines


def test_running_job_is_not_submitted_again(sandbox):
    sandbox.ok("submit", "a", "design", "NET")
    (sandbox.jobs / "a" / "STATUS").write_text("running\n")

    result = sandbox.run("submit", "a", "design", "NET")

    assert result.returncode != 0
    assert "is running" in result.stdout


def test_status(sandbox):
    sandbox.ok("submit", "a", "design", "NET")

    assert "runner: not running" in sandbox.ok("status")
    assert sandbox.ok("job-status", "a").strip() == "submitted"
    assert sandbox.ok("job-status", "b").strip() == "missing"


def test_fetch_and_warnings(sandbox):
    out = sandbox.jobs / "a" / "out"
    out.mkdir(parents=True)
    (out / "vivado.log").write_text(
        "WARNING: [Synth 1] x\nCRITICAL WARNING: [Synth 2] y\nINFO: z\n"
    )

    sandbox.ok("fetch", "a", "reports")
    everything = sandbox.ok("warnings", "a")
    critical = sandbox.ok("warnings", "a", "--critical")

    assert (sandbox.project / "reports" / "vivado.log").exists()
    assert "Synth 1" in everything and "Synth 2" in everything
    assert "Synth 1" not in critical and "Synth 2" in critical


def test_clear_skips_running_jobs(sandbox):
    for name in ("run_1", "run_2", "other"):
        sandbox.ok("submit", name, "design", "NET")
    (sandbox.jobs / "run_2" / "STATUS").write_text("running\n")

    sandbox.ok("clear", "run_*")

    assert not (sandbox.jobs / "run_1").exists()
    assert (sandbox.jobs / "run_2").exists()
    assert (sandbox.jobs / "other").exists()
