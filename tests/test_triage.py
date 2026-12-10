import unittest,tempfile
from pathlib import Path
from triage import classify,ingest,review,metrics,evaluate
class TestTriage(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify("refund")[0],"billing")
        self.assertEqual(classify("app crashes")[0],"technical")
        self.assertEqual(classify("hello")[0],"general")
    def test_empty(self):
        with self.assertRaises(ValueError): classify("")
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.sqlite"
            self.assertEqual(ingest(db,"sample.csv")["inserted"],3)
            self.assertEqual(ingest(db,"sample.csv")["inserted"],0)
            review(db,"1","billing")
            self.assertEqual(metrics(db)["accuracy"],1)
            with self.assertRaises(ValueError): review(db,"1","billing")
    def test_invalid_batch(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.sqlite"; p=Path(d)/"bad.csv"
            p.write_text("id,message\n1,hello\n2,\n")
            with self.assertRaises(ValueError): ingest(db,p)
            self.assertEqual(metrics(db)["total"],0)
    def test_evaluation(self):
        self.assertEqual(evaluate("evaluation.csv")["correct"],9)
