"""
Python access to the Vivado Docker CLI (scripts/vivado_client.sh).

Usage:
    docker = VivadoDocker()
    docker.submit("my_net", "build/my_net", "NET")
    print(docker.status("my_net"))
    docker.fetch("my_net", "build/reports/my_net")
    docker.clear("my_net")
"""

import os
import subprocess
from pathlib import Path


def get_path_to_project() -> Path:
    """Getting the path to the project templates
    :return:    String with path"""
    for folder in (Path.cwd(), *Path.cwd().parents):
        if (folder / "pyproject.toml").is_file():
            return folder.resolve().absolute()
    raise FileNotFoundError(f"no pyproject.toml in {Path.cwd()} or above")


class VivadoDocker:
    def __init__(self, home: str | Path | None = None) -> None:
        """
        :param home: Folder of the Docker setup with the folder jobs.
                     Defaults to VIVADO_HOME of config.sh.
        """
        self.scripts = Path(__file__).resolve().parent / "scripts"
        self.cli = self.scripts / "vivado_client.sh"

        folder = home or self._config_home()
        self.home = Path(folder).expanduser()

    @property
    def jobs(self) -> Path:
        """Folder with the job folders."""
        return self.home / "jobs"

    def start(self, restart: bool = False) -> subprocess.Popen:
        """Starts Docker, the container and the runner. A running runner is left alone.

        :param restart: Stop runner and Vivado first, a running job is marked as stopped
        """
        return subprocess.Popen(
            ["bash", str(self.cli), "start", *(["--restart"] if restart else [])],
            env=self._env(),
        )

    def stop(self, container: bool = False) -> None:
        """Stops the runner and Vivado."""
        self._run("stop", *(["--container"] if container else []))

    def submit(
        self,
        name: str,
        source: str | Path,
        top: str,
        part: str = "xc7s15ftgb196-2",
        period: float = 10.0,
        mode: str = "ooc",
        clock_port: str = "CLK_SYS",
        **options: str,
    ) -> None:
        """Submits a new Vivado build."""
        arguments = [
            name,
            str(source),
            top,
            "--part",
            part,
            "--period",
            str(period),
            "--mode",
            mode,
            "--clock-port",
            clock_port,
        ]

        for key, value in options.items():
            arguments.extend(["--option", f"{key}={value}"])

        self._run("submit", *arguments)

    def status(self, name: str = "*") -> str:
        """Returns runner and job status."""
        return self._run("status", name).stdout

    def job_status(self, name: str) -> str:
        """Returns the STATUS of one job."""
        file = self.jobs / name / "STATUS"
        return file.read_text().strip() if file.exists() else "missing"

    def fetch(self, name: str, destination: str | Path) -> None:
        """Fetches reports, logs and checkpoints."""
        self._run("fetch", name, str(destination))

    def warnings(self, name: str, critical: bool = False) -> str:
        """Returns Vivado warnings of a job."""
        return self._run("warnings", name, *(["--critical"] if critical else [])).stdout

    def clear(self, name: str = "*") -> str:
        """Deletes job folders."""
        return self._run("clear", name).stdout

    def _config_home(self) -> str:
        result = subprocess.run(
            [
                "bash",
                "-c",
                'source "$1" && echo "$VIVADO_HOME"',
                "bash",
                str(self.scripts / "config.sh"),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()

    def _env(self) -> dict[str, str]:
        return {
            **os.environ,
            "VIVADO_HOME": str(self.home),
        }

    def _run(
        self,
        command: str,
        *arguments: str,
    ) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(self.cli), command, *arguments],
            check=True,
            capture_output=True,
            text=True,
            env=self._env(),
        )
