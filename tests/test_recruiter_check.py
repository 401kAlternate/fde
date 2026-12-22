import unittest
from unittest.mock import patch

import recruiter_check as review


def sample(passed=True):
    return {"passed": passed, "observations": ["Synthetic result"], "scope": "Local only"}


class RecruiterCheckTests(unittest.TestCase):
    def test_all_cases_and_formats(self):
        report = review.run_review((lambda: sample(),) * 4, source_ref="a"*40)
        self.assertTrue(report["passed"])
        self.assertEqual(report["cases_passed"], 4)
        rendered = review.as_markdown(report)
        self.assertIn("4/4 passed (PASS)", rendered)
        self.assertIn("004 — AI release decision: PASS", rendered)
        self.assertIn("not paid client deployments", rendered)
        self.assertIn("a"*40, rendered)

    def test_one_failure_does_not_hide_other_results(self):
        report = review.run_review((lambda: sample(), lambda: sample(False),
                                    lambda: sample(), lambda: sample()))
        self.assertFalse(report["passed"])
        self.assertEqual(report["cases_passed"], 3)
        self.assertEqual(report["cases"][1]["status"], "FAIL")
        self.assertEqual(report["cases"][3]["status"], "PASS")

    def test_exception_does_not_leak_payload(self):
        def broken():
            raise RuntimeError("secret-should-not-appear")
        report = review.run_review((broken, lambda: sample(), lambda: sample(), lambda: sample()))
        self.assertFalse(report["passed"])
        self.assertEqual(report["cases"][0]["status"], "ERROR")
        self.assertNotIn("secret-should-not-appear", review.as_markdown(report))

    def test_missing_cases_and_invalid_ref_rejected(self):
        with self.assertRaises(ValueError):
            review.run_review((lambda: sample(),))
        with self.assertRaises(ValueError):
            review.run_review(source_ref="not a SHA")

    def test_malformed_evidence_fails_closed(self):
        report = review.run_review((lambda: sample("false"), lambda: sample(),
                                    lambda: sample(), lambda: sample()))
        self.assertFalse(report["passed"])
        self.assertEqual(report["cases"][0]["status"], "ERROR")

    def test_expected_hold_is_valid_exercise_not_production_go(self):
        dataset = {"samples": 10, "paired_corrected_errors": 2, "paired_new_errors": 1,
                   "gate": {"passed": False}, "review_replay": {"all_cases_require_human_approval": True}}
        result = {"datasets": {"regression": dataset, "challenge": dataset},
                  "synthetic_gate_passed": False, "decision": "HOLD_SHADOW_ONLY",
                  "production_promotion_allowed": False, "human_approval_required": True,
                  "scope": "synthetic"}
        with patch("release_gate.run", return_value=result):
            output = review.run_ai()
            self.assertTrue(output["passed"])
            self.assertIn("Synthetic quality gate: FAIL", output["observations"])
            self.assertIn("Production promotion allowed: False", output["observations"])
            result["production_promotion_allowed"] = True
            self.assertFalse(review.run_ai()["passed"])


if __name__ == "__main__":
    unittest.main()
