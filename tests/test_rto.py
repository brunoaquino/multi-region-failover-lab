import unittest

from failover_lab.dns import HealthPolicy
from failover_lab.rto import (
    RtoError,
    claimed_rto_is_fairy_tale,
    detection_seconds,
    rto_bounds,
    typical_public_dns_failover_seconds,
)
from failover_lab.watch import simulate_cached_failover


class BoundsTests(unittest.TestCase):
    def test_lab_bounds_are_detection_then_ttl(self) -> None:
        policy = HealthPolicy(interval_seconds=1.0, unhealthy_threshold=2)
        self.assertEqual(detection_seconds(policy), 2.0)
        self.assertEqual(rto_bounds(2.0, policy), (2.0, 4.0))

    def test_typical_public_dns_is_minutes_not_30s(self) -> None:
        floor = typical_public_dns_failover_seconds()
        self.assertEqual(floor, 150.0)
        self.assertGreater(floor, 30.0)

    def test_thirty_seconds_is_a_fairy_tale_on_the_typical_recipe(self) -> None:
        policy = HealthPolicy(interval_seconds=30.0, unhealthy_threshold=3)
        self.assertTrue(
            claimed_rto_is_fairy_tale(30.0, ttl_seconds=60.0, policy=policy)
        )
        self.assertFalse(
            claimed_rto_is_fairy_tale(150.0, ttl_seconds=60.0, policy=policy)
        )

    def test_rejects_zero_ttl(self) -> None:
        policy = HealthPolicy(interval_seconds=1.0, unhealthy_threshold=1)
        with self.assertRaises(RtoError):
            rto_bounds(0.0, policy)


class SimulationTests(unittest.TestCase):
    def test_cached_client_recovers_at_ttl_not_at_first_failure(self) -> None:
        # Cache at t=0 (expires 2). Checks at t=1 (still a) and t=2 (flip + refresh).
        elapsed = simulate_cached_failover(
            ttl_seconds=2.0,
            interval_seconds=1.0,
            unhealthy_threshold=2,
        )
        self.assertGreaterEqual(elapsed, 2.0)
        self.assertLess(elapsed, 2.2)


if __name__ == "__main__":
    unittest.main()
