import re
from dataclasses import dataclass
from pathlib import Path
from shutil import copyfile


def copy_osscad_implementation_results(path2project: Path, path2save: Path) -> None:
    """Function for copying a skeleton to test structures on FPGAs
    :param path2project:    Path to OSS CAD build folder
    :param path2save:       Path with destination folder to copy all files into
    :return:                None
    """
    if not path2project.exists() and not path2project.is_dir():
        raise FileNotFoundError(f"Folder {path2project} does not exist")

    reports = sorted(path2project.glob("*.rpt"))
    if not reports:
        raise FileNotFoundError("No reports results found")
    # *.bin for Lattice, *.bit for AMD and GateMate
    bitstreams = sorted([*path2project.glob("*.bin"), *path2project.glob("*.bit")])
    if not bitstreams:
        raise FileNotFoundError("No bitstream found")
    file_copy = [*bitstreams, *reports]

    path2save.mkdir(parents=True, exist_ok=True)
    for file in file_copy:
        copyfile(src=file.absolute(), dst=path2save / file.name)


_FMAX = re.compile(
    r"Max frequency for clock\s+'([^']+)':\s*([\d.]+)\s*MHz\s*"
    r"\((?:PASS|FAIL) at\s*([\d.]+)\s*MHz\)"
)


@dataclass(frozen=True)
class NextpnrTimingSummary:
    """Timing of the critical path, with several clocks of the clock closest to failing."""

    logic_levels: int
    total_path_delay_ns: float
    max_frequency_mhz: float
    clock: str = ""
    target_mhz: float | None = None

    @classmethod
    def from_rpt(cls, path: Path) -> "NextpnrTimingSummary":
        """Reads *_timing.rpt (icetime or nextpnr), without it the log *_util_impl.rpt."""
        files = list(path.glob("*_timing.rpt")) or list(path.glob("*_util_impl.rpt"))
        if not files:
            raise FileNotFoundError(f"No timing report in {path}")
        text = files[0].read_text()

        if "Total number of logic levels" in text or "Total path delay" in text:
            return cls._from_icetime(text)
        return cls._from_nextpnr(text)

    @classmethod
    def _from_icetime(cls, text: str) -> "NextpnrTimingSummary":
        levels_match = re.search(r"Total number of logic levels:\s*(\d+)", text)
        if not levels_match:
            raise ValueError("Total number of logic levels not found")

        delay_match = re.search(
            r"Total path delay:\s*([\d.]+)\s*ns\s*\(([\d.]+)\s*MHz\)", text
        )
        if not delay_match:
            raise ValueError("Total path delay not found")

        return cls(
            logic_levels=int(levels_match.group(1)),
            total_path_delay_ns=float(delay_match.group(1)),
            max_frequency_mhz=float(delay_match.group(2)),
        )

    @classmethod
    def _from_nextpnr(cls, text: str) -> "NextpnrTimingSummary":
        # nextpnr reports after placement and after routing, the last values count
        clocks = {
            m.group(1): (float(m.group(2)), float(m.group(3)))
            for m in _FMAX.finditer(text)
        }
        if not clocks:
            raise ValueError("Max frequency of a clock not found")
        clock = min(clocks, key=lambda name: clocks[name][0] / clocks[name][1])
        fmax, target = clocks[clock]

        paths = re.findall(
            rf"Critical path report for clock '{re.escape(clock)}'"
            r"(.*?[\d.]+ ns logic, [\d.]+ ns routing)",
            text,
            re.DOTALL,
        )
        if not paths:
            raise ValueError(f"Critical path report of clock '{clock}' not found")
        logic, routing = re.search(
            r"([\d.]+) ns logic, ([\d.]+) ns routing", paths[-1]
        ).groups()

        return cls(
            logic_levels=len(re.findall(r"^Info:\s+logic\s", paths[-1], re.MULTILINE)),
            total_path_delay_ns=round(float(logic) + float(routing), 3),
            max_frequency_mhz=fmax,
            clock=clock,
            target_mhz=target,
        )


@dataclass(frozen=True)
class NextpnrUtilizationEntry:
    used: int
    available: int


@dataclass(frozen=True)
class NextpnrUtilizationSummary:
    entries: dict[str, NextpnrUtilizationEntry]

    @classmethod
    def from_rpt(cls, path: Path) -> "NextpnrUtilizationSummary":
        files = list(path.glob("*_util_impl.rpt"))
        text = files[0].read_text()

        section_match = re.search(r"Info: Device utilisation:\n((?:Info:.*\n?)+)", text)
        if not section_match:
            raise ValueError("Device utilisation section not found")

        entries: dict[str, NextpnrUtilizationEntry] = {}
        line_pattern = re.compile(r"Info:\s*([A-Za-z0-9_]+):\s*(\d+)/\s*(\d+)\s*(\d+)%")
        for line in section_match.group(1).splitlines():
            m = line_pattern.match(line.strip())
            if not m:
                continue
            name, used, available, _ = m.groups()
            entries[name] = NextpnrUtilizationEntry(
                used=int(used), available=int(available)
            )

        return cls(entries=entries)


@dataclass(frozen=True)
class NextpnrMetrics:
    utilization: NextpnrUtilizationSummary
    timing: NextpnrTimingSummary

    @classmethod
    def from_rpt(cls, path: Path) -> "NextpnrMetrics":
        return cls(
            utilization=NextpnrUtilizationSummary.from_rpt(path),
            timing=NextpnrTimingSummary.from_rpt(path),
        )
