"""Active-passive DNS analog: health checks flip the answer; clients cache TTL."""

from __future__ import annotations

from dataclasses import dataclass


class DnsError(ValueError):
    """The resolver or cache cannot be constructed from the given inputs."""


@dataclass(frozen=True)
class HealthPolicy:
    interval_seconds: float
    unhealthy_threshold: int
    healthy_threshold: int = 1

    def __post_init__(self) -> None:
        if self.interval_seconds <= 0:
            raise DnsError("health interval must be positive")
        if self.unhealthy_threshold < 1:
            raise DnsError("unhealthy_threshold must be >= 1")
        if self.healthy_threshold < 1:
            raise DnsError("healthy_threshold must be >= 1")


@dataclass(frozen=True)
class DnsAnswer:
    region: str
    ttl_seconds: float
    issued_at: float


class FailoverResolver:
    """Authoritative failover. Detection is interval × consecutive failures."""

    def __init__(
        self,
        *,
        primary: str,
        standby: str,
        ttl_seconds: float,
        policy: HealthPolicy,
    ) -> None:
        if not primary or not standby:
            raise DnsError("primary and standby region names are required")
        if primary == standby:
            raise DnsError("primary and standby must be different regions")
        if ttl_seconds <= 0:
            raise DnsError("ttl_seconds must be positive")
        self.primary = primary
        self.standby = standby
        self.ttl_seconds = ttl_seconds
        self.policy = policy
        self.active = primary
        self._primary_failures = 0
        self._primary_successes = 0

    def observe_primary(self, ok: bool) -> str:
        """Record one health-check sample. Returns the region now in the answer."""
        if ok:
            self._primary_failures = 0
            self._primary_successes += 1
            if self._primary_successes >= self.policy.healthy_threshold:
                self.active = self.primary
        else:
            self._primary_successes = 0
            self._primary_failures += 1
            if self._primary_failures >= self.policy.unhealthy_threshold:
                self.active = self.standby
        return self.active

    def answer(self, now: float) -> DnsAnswer:
        return DnsAnswer(
            region=self.active,
            ttl_seconds=self.ttl_seconds,
            issued_at=now,
        )


class TtlCache:
    """Stub resolver cache. Worst-case remaining TTL is the full TTL."""

    def __init__(self) -> None:
        self._answer: DnsAnswer | None = None
        self._expires_at: float = 0.0

    def lookup(self, resolver: FailoverResolver, now: float) -> DnsAnswer:
        if self._answer is None or now >= self._expires_at:
            self._answer = resolver.answer(now)
            self._expires_at = now + self._answer.ttl_seconds
        return self._answer
