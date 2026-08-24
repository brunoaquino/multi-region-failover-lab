"""RTO bounds for DNS failover. A 30-second claim loses to the arithmetic."""

from __future__ import annotations

from failover_lab.dns import HealthPolicy


class RtoError(ValueError):
    """The RTO budget cannot be built from the given knobs."""


# Common public-DNS failover recipe. Not a vendor promise and not this lab.
TYPICAL_HEALTH_INTERVAL_SECONDS = 30.0
TYPICAL_UNHEALTHY_THRESHOLD = 3
TYPICAL_TTL_SECONDS = 60.0


def detection_seconds(policy: HealthPolicy) -> float:
    """Time until the resolver stops answering the dead primary."""
    return policy.interval_seconds * policy.unhealthy_threshold


def rto_bounds(ttl_seconds: float, policy: HealthPolicy) -> tuple[float, float]:
    """Best case (cache just expired) and worst case (full remaining TTL)."""
    if ttl_seconds <= 0:
        raise RtoError("ttl_seconds must be positive")
    floor = detection_seconds(policy)
    return (floor, floor + ttl_seconds)


def typical_public_dns_failover_seconds() -> float:
    """Order-of-magnitude floor for the common 30s × 3 + 60s TTL recipe.

    This is the opposite of a 30-second fairy tale. Recursors often add more.
    """
    policy = HealthPolicy(
        interval_seconds=TYPICAL_HEALTH_INTERVAL_SECONDS,
        unhealthy_threshold=TYPICAL_UNHEALTHY_THRESHOLD,
    )
    _floor, ceiling = rto_bounds(TYPICAL_TTL_SECONDS, policy)
    return ceiling


def claimed_rto_is_fairy_tale(
    claimed_seconds: float,
    *,
    ttl_seconds: float,
    policy: HealthPolicy,
) -> bool:
    """True when the claim is shorter than detection + 0 remaining TTL."""
    if claimed_seconds < 0:
        raise RtoError("claimed RTO cannot be negative")
    floor, _ceiling = rto_bounds(ttl_seconds, policy)
    return claimed_seconds < floor
