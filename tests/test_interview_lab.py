import contextlib
import io
import unittest
from unittest.mock import patch

import interview_lab as lab


class InterviewLabTests(unittest.TestCase):
    def test_disposable_change_rehearsal(self):
        report = lab.run_lab()
        self.assertTrue(report["passed"])
        self.assertEqual(report["cases"], 6)
        self.assertEqual(report["before_24h"]["overdue"], 1)
        self.assertEqual(report["what_if_8h"]["overdue"], 2)
        self.assertEqual(report["new_escalations"], {"old_policy": 1, "new_policy": 1, "repeat": 0})
        self.assertEqual(len(report["checks"]), 6)

    def test_regression_fails_closed(self):
        with patch("interview_lab.escalation.scan", return_value=0):
            report = lab.run_lab()
            self.assertFalse(report["passed"])
            self.assertFalse(report["checks"]["new_escalation_only"])

    def test_baseline_cli(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(lab.main([]), 0)
        self.assertIn('"passed": true', output.getvalue())

    def test_optional_extension_missing(self):
        with patch("interview_lab.sla.warning_cases", None, create=True):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(lab.main(["--check-warning"]), 2)
        self.assertIn("NOT_IMPLEMENTED", output.getvalue())

    def test_optional_extension_incorrect(self):
        result = lab.check_warning(lambda *args: [])
        self.assertEqual(result["status"], "FAIL")
        self.assertFalse(result["checks"]["two_hour_boundary"])
        self.assertTrue(result["checks"]["no_cases"])

    def test_optional_extension_harness_accepts_expected_behavior(self):
        # Known-response test double tests the assessor, not a shipped policy.
        def double(rows, target, warning, now):
            if target <= 0 or warning <= 0 or warning > target:
                raise ValueError("bad threshold")
            if rows and target == 8:
                return {1: ["open-7h", "open-8h"], 2: ["open-6h", "open-7h", "open-8h"]}[warning]
            return []
        self.assertEqual(lab.check_warning(double)["status"], "PASS")

    def test_optional_extension_rejects_mutation(self):
        def mutating(rows, target, warning, now):
            rows.clear()
            return []
        self.assertFalse(lab.check_warning(mutating)["checks"]["none_in_window"])


if __name__ == "__main__":
    unittest.main()
