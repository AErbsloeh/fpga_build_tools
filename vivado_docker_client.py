"""Python access to the scripts in utils/vivado_docker (usage of the scripts, no own logic).

    docker = VivadoDocker()
    docker.submit("my_net", "build/my_net", "NET")
    print(docker.status("my_net"))
    docker.fetch("my_net", "build/reports/my_net")
    docker.clear("my_net")
"""

import os
import subprocess
from pathlib import Path


class VivadoDocker:
    def __init__(self, home: str | Path | None = None) -> None:
        """
        :param home: Folder of the Docker setup with the folder jobs (default: VIVADO_HOME of the
            environment, else of config.sh)
        """
        self.scripts = Path(__file__).resolve().parent / "vivado_docker"
        folder = home or self._config_home()
        self.home = Path(folder).expanduser()

    @property
    def jobs(self) -> Path:
        """Folder with the job folders."""
        return self.home / "jobs"

    def start(self) -> subprocess.Popen:
        """Starts Docker, the container and the runner (start.sh keeps running to keep the Mac awake).

        :return: The running process of start.sh, stop it with terminate()
        """
        return subprocess.Popen([str(self.scripts / "start.sh")], env=self._env())

    def stop(self, container: bool = False) -> None:
        """Stops the runner and Vivado, a running job is marked as stopped.

        :param container: Also stop the container
        """
        self._run("stop.sh", *(["--container"] if container else []))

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
        """Copies the Verilog, VHDL, mem and xdc files of a folder into a new job and queues it.

        :param name: Name of the job
        :param source: Folder with the files of the design
        :param top: Name of the top module
        :param part: FPGA part
        :param period: Clock period in ns
        :param mode: ooc (out of context) or full (with implementation and bitstream)
        :param clock_port: Name of the clock port
        :param options: Further KEY=VALUE entries of job.env, e.g. STOP="synth" or NET_CELL="NETWORK"
        """
        self._run(
            "submit.sh",
            name,
            str(source),
            top,
            part,
            str(period),
            mode,
            clock_port,
            *(f"{key}={value}" for key, value in options.items()),
        )

    def status(self, name: str = "*") -> str:
        """Output of status.sh: runner, current job and the STATUS of the jobs.

        :param name: Job name or pattern with *
        :return: The text of status.sh
        """
        return self._run("status.sh", name).stdout

    def job_status(self, name: str) -> str:
        """STATUS of one job.

        :param name: Name of the job
        :return: Content of the file STATUS, "missing" if the job does not exist
        """
        file = self.jobs / name / "STATUS"
        return file.read_text().strip() if file.exists() else "missing"

    def fetch(self, name: str, destination: str | Path) -> None:
        """Copies the results (reports, logs, checkpoints) of a job.

        :param name: Name of the job
        :param destination: Folder for the results
        """
        self._run("fetch.sh", name, str(destination))

    def warnings(self, name: str, critical: bool = False) -> str:
        """Warnings of the Vivado log of a job, counted by message.

        :param name: Name of the job or a folder with a vivado.log
        :param critical: Only the critical warnings
        :return: The text of warnings.sh
        """
        return self._run("warnings.sh", name, *(["critical"] if critical else [])).stdout

    def clear(self, name: str = "*") -> str:
        """Deletes job folders, running jobs are skipped.

        :param name: Job name or pattern with * (default: all jobs)
        :return: The text of clear.sh
        """
        return self._run("clear.sh", name).stdout

    def _config_home(self) -> str:
        result = subprocess.run(
            ["bash", "-c", 'source "$1" && echo "$VIVADO_HOME"', "bash", str(self.scripts / "config.sh")],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()

    def _env(self) -> dict[str, str]:
        return {**os.environ, "VIVADO_HOME": str(self.home)}

    def _run(self, script: str, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(self.scripts / script), *arguments],
            check=True,
            capture_output=True,
            text=True,
            env=self._env(),
        )
