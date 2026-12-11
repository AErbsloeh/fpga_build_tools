"""Entry points of the commands vivado-jobs and oss-jobs, they hand over to the Bash CLIs."""

import os
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent / "scripts"


def _bash(script: Path, arguments: list[str]) -> None:
    os.execvp("bash", ["bash", str(script), *arguments])


def vivado_jobs() -> None:
    _bash(SCRIPTS / "vivado" / "vivado_jobs.sh", sys.argv[1:])


def oss_jobs(argv: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if argv is None else argv
    if arguments[:1] == ["init"]:
        from .oss_cad import init

        init(arguments[1] if len(arguments) > 1 else None)
        return
    _bash(SCRIPTS / "oss" / "oss_jobs.sh", arguments)
