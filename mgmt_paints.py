"""Re-export all management console painters."""

from mgmt_paints_core import paint_heatmap, paint_overview, paint_throughput
from mgmt_paints_ops import (
    paint_energy, paint_errors, paint_funnel, paint_traffic, paint_twin,
)

PAINTERS = {
    "overview": paint_overview,
    "heatmap": paint_heatmap,
    "throughput": paint_throughput,
    "energy": paint_energy,
    "traffic": paint_traffic,
    "funnel": paint_funnel,
    "twin": paint_twin,
    "errors": paint_errors,
}
