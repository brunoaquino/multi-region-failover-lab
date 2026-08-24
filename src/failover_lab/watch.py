"""Hit /resolve with a TTL cache, then /asset on the cached origin."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Mapping
from urllib.parse import urljoin

from failover_lab.dns import DnsAnswer, FailoverResolver, HealthPolicy, TtlCache


class WatchError(RuntimeError):
    """The watcher could not complete a baseline or failover sample."""


def fetch_json(url: str, timeout: float) -> dict[str, object]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise WatchError(f"GET {url} failed: {exc}") from exc
    if not isinstance(payload, dict):
        raise WatchError(f"GET {url} did not return an object")
    return payload


def fetch_asset_region(origin: str, timeout: float) -> str | None:
    url = urljoin(origin.rstrip("/") + "/", "asset")
    try:
        payload = fetch_json(url, timeout)
    except WatchError:
        return None
    region = payload.get("region")
    return region if isinstance(region, str) else None


def read_resolve(url: str, timeout: float) -> dict[str, object]:
    return fetch_json(url, timeout)


class LiveCache:
    """TTL cache fed by the compose resolver, not the in-process model."""

    def __init__(self, resolve_url: str, timeout: float) -> None:
        self.resolve_url = resolve_url
        self.timeout = timeout
        self._answer: DnsAnswer | None = None
        self._expires_at = 0.0

    @property
    def ttl_seconds(self) -> float | None:
        return None if self._answer is None else self._answer.ttl_seconds

    def lookup(self, now: float) -> DnsAnswer:
        if self._answer is None or now >= self._expires_at:
            payload = read_resolve(self.resolve_url, self.timeout)
            region = payload.get("region")
            ttl = payload.get("ttl_seconds")
            if not isinstance(region, str) or not isinstance(ttl, (int, float)):
                raise WatchError(f"bad /resolve payload: {payload!r}")
            self._answer = DnsAnswer(
                region=region, ttl_seconds=float(ttl), issued_at=now
            )
            self._expires_at = now + self._answer.ttl_seconds
        return self._answer


def wait_for_region(
    *,
    resolve_url: str,
    origins: Mapping[str, str],
    expect: str,
    timeout: float,
    probe_timeout: float,
) -> dict[str, object]:
    """Poll a TTL-caching client until /asset comes from ``expect``."""
    if expect not in origins:
        raise WatchError(f"no origin mapped for region {expect!r}")
    cache = LiveCache(resolve_url, probe_timeout)
    deadline = time.monotonic() + timeout
    last_region: str | None = None
    while time.monotonic() < deadline:
        now = time.monotonic()
        answer = cache.lookup(now)
        origin = origins.get(answer.region)
        if origin is None:
            raise WatchError(f"no origin mapped for region {answer.region!r}")
        last_region = fetch_asset_region(origin, probe_timeout)
        if last_region == expect:
            return {
                "region": last_region,
                "cached_answer": answer.region,
                "ttl_seconds": answer.ttl_seconds,
            }
        time.sleep(0.1)
    raise WatchError(
        f"did not observe region {expect!r} within {timeout}s "
        f"(last asset region={last_region!r})"
    )


def simulate_cached_failover(
    *,
    ttl_seconds: float,
    interval_seconds: float,
    unhealthy_threshold: int,
    step: float = 0.1,
) -> float:
    """In-process drill: cache primary, mark it dead, wait until the client sees b."""
    resolver = FailoverResolver(
        primary="a",
        standby="b",
        ttl_seconds=ttl_seconds,
        policy=HealthPolicy(
            interval_seconds=interval_seconds,
            unhealthy_threshold=unhealthy_threshold,
        ),
    )
    cache = TtlCache()
    t = 0.0
    cache.lookup(resolver, t)
    next_check = interval_seconds
    while t <= 60.0:
        t = round(t + step, 10)
        if t + 1e-9 >= next_check:
            resolver.observe_primary(False)
            next_check = round(next_check + interval_seconds, 10)
        if cache.lookup(resolver, t).region == "b":
            return round(t, 3)
    raise WatchError("in-process failover did not flip")
