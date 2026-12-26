import unittest

from ci_summary import summary


class SummaryTest(unittest.TestCase):
    def test_orders_jobs_across_pages_and_keeps_failures(self):
        start = "2026-01-01T12:00:00Z"
        finish = "2026-01-01T12:01:03Z"
        failed = {
            "name": "Vet and race / shared packages",
            "started_at": start,
            "completed_at": finish,
            "conclusion": "failure",
            "steps": [
                {"name": "Restore the shared race build", "started_at": start,
                 "completed_at": "2026-01-01T12:00:05Z"},
                {"name": "Vet", "started_at": start, "completed_at": "2026-01-01T12:00:07Z"},
                {"name": "Race tests", "started_at": "2026-01-01T12:00:12Z",
                 "completed_at": finish, "conclusion": "failure"},
            ],
        }
        cancelled = {"name": "Vet and race / api", "conclusion": "cancelled", "steps": None}
        report = summary([{"jobs": [cancelled]}, {"jobs": [failed, {"name": "reference"}]}])
        self.assertEqual(report.splitlines()[-2:], [
            "| shared packages | Race tests failed | 5s | 7s | 51s | 63s |",
            "| api | cancelled | - | - | - | - |",
        ])

    def test_skipped_phase(self):
        stamp = "2026-01-01T12:00:00Z"
        job = {
            "name": "Vet and race / newservice",
            "conclusion": "success",
            "steps": [
                {"name": "Vet", "conclusion": "skipped", "started_at": stamp, "completed_at": stamp},
                {"name": "Race tests", "started_at": stamp, "completed_at": stamp},
            ],
        }
        self.assertIn("| newservice | success | - | - | 0s | - |", summary([{"jobs": [job]}]))

    def test_no_products(self):
        self.assertEqual(summary([{"jobs": []}]), "No product timings available.")
