"""Build a failover report. Lab timings never become production numbers."""

from __future__ import annotations

from typing import Any, Mapping

from failover_lab.dns import HealthPolicy
from failover_lab.rto import rto_bounds
from failover_lab.vanity import reject_fairy_tale

FILL_IN = "[FILL IN]"

DISCLAIMER = (
    "Lab timings are this machine, this TTL, this compose stack. "
    "They are not a production RTO or a production invoice and must not "
    "be copied onto a slide. This lab is not active-active and does not "
    "claim a 30-second RTO."
)


class ReportError(ValueError):
    """The failover report cannot be built from the given inputs."""


def build_report(
    *,
    lab_rto_seconds: float,
    baseline_region: str,
    failover_region: str,
    ttl_seconds: float,
    health_interval_seconds: float,
    unhealthy_threshold: int,
) -> dict[str, Any]:
    """Return a report that keeps production RTO and cost as explicit blanks."""
    if lab_rto_seconds < 0:
        raise ReportError("lab RTO cannot be negative")
    if not baseline_region or not failover_region:
        raise ReportError("baseline and failover regions are required")
    if baseline_region == failover_region:
        raise ReportError("failover region must differ from the baseline")

    policy = HealthPolicy(
        interval_seconds=health_interval_seconds,
        unhealthy_threshold=unhealthy_threshold,
    )
    floor, ceiling = rto_bounds(ttl_seconds, policy)
    reject_fairy_tale(DISCLAIMER)

    report = {
        "mode": "active-passive-dns-failover",
        "object": "static-read-origin",
        "baseline_region": baseline_region,
        "failover_region": failover_region,
        "lab_rto_seconds": round(float(lab_rto_seconds), 3),
        "lab_ttl_seconds": ttl_seconds,
        "lab_health_interval_seconds": health_interval_seconds,
        "lab_unhealthy_threshold": unhealthy_threshold,
        "lab_rto_floor_seconds": round(floor, 3),
        "lab_rto_ceiling_seconds": round(ceiling, 3),
        "production_rto": FILL_IN,
        "production_monthly_cost": FILL_IN,
        "forbidden_claim": "active-active with 30s RTO",
        "disclaimer": DISCLAIMER,
    }
    if not production_fields_are_blank(report):
        raise ReportError("production fields must stay [FILL IN]")
    return report


def production_fields_are_blank(report: Mapping[str, Any]) -> bool:
    return (
        report.get("production_rto") == FILL_IN
        and report.get("production_monthly_cost") == FILL_IN
    )
