import unittest
from pathlib import Path

from failover_lab.report import (
    DISCLAIMER,
    FILL_IN,
    ReportError,
    build_report,
    production_fields_are_blank,
)
from failover_lab.vanity import VanityError, reject_fairy_tale


class ReportTests(unittest.TestCase):
    def _report(self, **overrides):
        payload = dict(
            lab_rto_seconds=3.14159,
            baseline_region="a",
            failover_region="b",
            ttl_seconds=2.0,
            health_interval_seconds=1.0,
            unhealthy_threshold=2,
        )
        payload.update(overrides)
        return build_report(**payload)

    def test_lab_timings_come_from_the_run(self) -> None:
        report = self._report()
        self.assertEqual(report["lab_rto_seconds"], 3.142)
        self.assertEqual(report["baseline_region"], "a")
        self.assertEqual(report["failover_region"], "b")
        self.assertEqual(report["mode"], "active-passive-dns-failover")

    def test_production_fields_stay_blank(self) -> None:
        report = self._report()
        self.assertEqual(report["production_rto"], FILL_IN)
        self.assertEqual(report["production_monthly_cost"], FILL_IN)
        self.assertTrue(production_fields_are_blank(report))
        self.assertNotEqual(report["production_rto"], report["lab_rto_seconds"])

    def test_disclaimer_forbids_slide_copy(self) -> None:
        report = self._report()
        self.assertEqual(report["disclaimer"], DISCLAIMER)
        self.assertIn("not a production RTO", report["disclaimer"])
        self.assertIn("30-second", report["disclaimer"])

    def test_rejects_same_region(self) -> None:
        with self.assertRaises(ReportError):
            self._report(failover_region="a")

    def test_rejects_negative_rto(self) -> None:
        with self.assertRaises(ReportError):
            self._report(lab_rto_seconds=-0.1)


class VanityTests(unittest.TestCase):
    def test_rejects_active_active_30s_slide(self) -> None:
        with self.assertRaises(VanityError):
            reject_fairy_tale("We run active-active with 30s RTO")

    def test_rejects_hyphenated_claim(self) -> None:
        with self.assertRaises(VanityError):
            reject_fairy_tale("active-active with a 30-second RTO in production")

    def test_honest_refusal_passes(self) -> None:
        reject_fairy_tale("No fake active-active with 30s RTO")
        reject_fairy_tale(DISCLAIMER)

    def test_unrelated_text_passes(self) -> None:
        reject_fairy_tale("Lab RTO is this run. Production stays [FILL IN].")


class DiagramTests(unittest.TestCase):
    def test_terraform_diagram_is_not_aws(self) -> None:
        text = Path("terraform/diagram.tf").read_text(encoding="utf-8")
        self.assertNotIn('provider "aws"', text)
        self.assertIn("[FILL IN]", text)
        self.assertIn("Do not apply this to AWS", text)


if __name__ == "__main__":
    unittest.main()
