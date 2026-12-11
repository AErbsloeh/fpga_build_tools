"""Entry point of the command vivado-docker, it hands the arguments to the Bash CLI."""

import os
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "scripts" / "vivado_client.sh"


def main() -> None:
    os.execvp("bash", ["bash", str(SCRIPT), *sys.argv[1:]])
