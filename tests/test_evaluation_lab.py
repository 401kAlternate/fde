import tempfile
import unittest
from pathlib import Path
from evaluation_lab import evaluate,baseline_report,FIXTURE

class EvaluationLabTest(unittest.TestCase):
    def test_frozen_baseline(self):
        r=baseline_report()
        self.assertEqual((r["samples"],r["correct"]),(60,40))
        self.assertEqual([r["per_class"][c]["support"] for c in ("billing","technical","general")],[20,20,20])
        self.assertAlmostEqual(r["macro_f1"],2/3)
        self.assertEqual(r["confusion_matrix"]["technical"],{"billing":1,"technical":10,"general":9})
        self.assertFalse(r["gate"]["passed"])
        self.assertEqual(len(r["errors"]),20)

    def test_perfect_and_zero_predicted_class(self):
        lookup={}
        import csv
        with FIXTURE.open() as f:
            for r in csv.DictReader(f): lookup[r["message"]]=r["expected_category"]
        self.assertTrue(evaluate(FIXTURE,lookup.__getitem__)["gate"]["passed"])
        r=evaluate(FIXTURE,lambda _: "general")
        self.assertEqual(r["per_class"]["billing"]["precision"],0)
        self.assertEqual(r["per_class"]["technical"]["recall"],0)

    def test_hash_and_invalid_inputs(self):
        with self.assertRaises(ValueError): evaluate(FIXTURE,expected_sha="0"*64)
        with self.assertRaises(ValueError): evaluate(FIXTURE,lambda _: "invalid")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"duplicate.csv"
            p.write_text("id,message,expected_category\n1,refund,billing\n1,login,technical\n")
            with self.assertRaises(ValueError): evaluate(p)

    def test_missing_class(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"missing.csv"
            p.write_text("id,message,expected_category\n1,refund,billing\n")
            with self.assertRaises(ValueError): evaluate(p)
