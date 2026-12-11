"""Parsers for the reports of Vivado and of the open source tools (nextpnr, icetime)."""

from .oss_cad import (
    NextpnrMetrics,
    NextpnrTimingSummary,
    NextpnrUtilizationSummary,
    copy_osscad_implementation_results,
)
from .vivado import (
    VivadoMetrics,
    VivadoPowerReport,
    VivadoPowerSummary,
    VivadoTimingSummary,
    VivadoUtilizationSummary,
    copy_vivado_implementation_results,
)

__all__ = [
    "NextpnrMetrics",
    "NextpnrTimingSummary",
    "NextpnrUtilizationSummary",
    "VivadoMetrics",
    "VivadoPowerReport",
    "VivadoPowerSummary",
    "VivadoTimingSummary",
    "VivadoUtilizationSummary",
    "copy_osscad_implementation_results",
    "copy_vivado_implementation_results",
]
