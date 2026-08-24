import unittest

from failover_lab.dns import DnsError, FailoverResolver, HealthPolicy, TtlCache


def _resolver(
    ttl: float = 2.0, interval: float = 1.0, threshold: int = 2
) -> FailoverResolver:
    return FailoverResolver(
        primary="a",
        standby="b",
        ttl_seconds=ttl,
        policy=HealthPolicy(interval_seconds=interval, unhealthy_threshold=threshold),
    )


class ResolverTests(unittest.TestCase):
    def test_stays_on_primary_until_threshold(self) -> None:
        resolver = _resolver()
        self.assertEqual(resolver.observe_primary(False), "a")
        self.assertEqual(resolver.observe_primary(False), "b")

    def test_failback_when_primary_recovers(self) -> None:
        resolver = _resolver()
        resolver.observe_primary(False)
        resolver.observe_primary(False)
        self.assertEqual(resolver.active, "b")
        self.assertEqual(resolver.observe_primary(True), "a")

    def test_rejects_same_region_twice(self) -> None:
        with self.assertRaises(DnsError):
            FailoverResolver(
                primary="a",
                standby="a",
                ttl_seconds=2,
                policy=HealthPolicy(interval_seconds=1, unhealthy_threshold=2),
            )


class CacheTests(unittest.TestCase):
    def test_client_keeps_dead_primary_until_ttl(self) -> None:
        resolver = _resolver(ttl=2.0, interval=1.0, threshold=2)
        cache = TtlCache()
        self.assertEqual(cache.lookup(resolver, 0.0).region, "a")
        resolver.observe_primary(False)
        resolver.observe_primary(False)
        self.assertEqual(resolver.active, "b")
        self.assertEqual(cache.lookup(resolver, 1.9).region, "a")
        self.assertEqual(cache.lookup(resolver, 2.0).region, "b")

    def test_refresh_picks_current_answer(self) -> None:
        resolver = _resolver()
        cache = TtlCache()
        cache.lookup(resolver, 0.0)
        resolver.observe_primary(False)
        resolver.observe_primary(False)
        self.assertEqual(cache.lookup(resolver, 2.0).region, "b")


if __name__ == "__main__":
    unittest.main()
