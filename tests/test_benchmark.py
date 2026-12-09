import unittest
from benchmark import benchmark
from economics import estimate
from triage import classify
class TestBenchmark(unittest.TestCase):
    def test_baseline(self):
        r=benchmark("evaluation.csv",lambda s:classify(s)[0])
        self.assertEqual(r["correct"],9)
        self.assertEqual(r["failures"],0)
    def test_failure(self):
        def broken(s): raise RuntimeError("offline")
        r=benchmark("evaluation.csv",broken)
        self.assertEqual(r["failures"],10)
        self.assertEqual(r["accuracy"],0)
    def test_economics(self):
        self.assertEqual(estimate(3600,60,30,100,500)["net_savings"],2500)
        with self.assertRaises(ValueError): estimate(-1,60,30,100,500)
