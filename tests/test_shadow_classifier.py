import os
import tempfile
import unittest
from unittest.mock import patch
from contextlib import closing
import candidate_classifier as candidate
import lifecycle as lc
from shadow_evaluation import compare,fixture_messages,CHALLENGE

class ShadowClassifierTest(unittest.TestCase):
    def test_model_integrity_and_determinism(self):
        self.assertEqual(len(fixture_messages(candidate.DEVELOPMENT)),90)
        self.assertFalse(fixture_messages(candidate.DEVELOPMENT)&fixture_messages(CHALLENGE))
        first=candidate.predict("The receipt was not sent")
        second=candidate.predict("The receipt was not sent")
        self.assertEqual(first,second)
        self.assertTrue(first["requires_review"])
        self.assertEqual(first["version"],candidate.VERSION)
        self.assertTrue(all(0<=v<=1 for v in first["scores"].values()))

    def test_low_evidence_and_validation(self):
        r=candidate.predict("💡💡")
        self.assertEqual((r["category"],r["attention"]),("general","low_evidence"))
        with self.assertRaises(ValueError): candidate.predict("")
        with self.assertRaises(ValueError): candidate.predict("a"*10001)

    def test_snapshot_results_and_gate(self):
        r=compare()
        self.assertEqual(r["deployment_mode"],"shadow_only")
        for key,n,old,new in [("regression_v1",60,40,56),("challenge_v2",45,19,38)]:
            d=r["datasets"][key]
            self.assertEqual((d["incumbent"]["samples"],d["incumbent"]["correct"],d["candidate"]["correct"]),(n,old,new))
            self.assertFalse(d["candidate"]["gate"]["passed"])
            self.assertEqual(sum(d["candidate_attention"].values()),n)

    def test_persisted_shadow_and_manual_review(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"test.sqlite")
            row=lc.intake(db,"a","My bank statement is wrong")
            self.assertEqual(row["prediction"],"general")
            shadow=lc.shadow_predictions(db,"a")[0]
            self.assertEqual(shadow["model_version"],candidate.VERSION)
            self.assertEqual(shadow["category"],"billing")
            self.assertIsNone(shadow["reviewed_category"])
            self.assertEqual(lc.get(db,"a")["status"],"pending")
            lc.approve(db,"a","technical","Operator")
            self.assertEqual(lc.shadow_predictions(db,"a")[0]["reviewed_category"],"technical")

    def test_failure_does_not_break_incumbent(self):
        with tempfile.TemporaryDirectory() as d, patch("candidate_classifier.predict",side_effect=OSError("fixture unavailable")):
            db=os.path.join(d,"test.sqlite")
            row=lc.intake(db,"a","refund")
            self.assertEqual(row["prediction"],"billing")
            self.assertEqual(lc.shadow_predictions(db,"a")[0]["attention"],"unavailable")
            lc.approve(db,"a","billing")
            self.assertEqual(lc.get(db,"a")["status"],"routed")

    def test_duplicate_intake_does_not_duplicate_shadow(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"test.sqlite")
            lc.intake(db,"a","refund")
            with self.assertRaises(sqlite3.IntegrityError): lc.intake(db,"a","login")
            self.assertEqual(len(lc.shadow_predictions(db,"a")),1)
