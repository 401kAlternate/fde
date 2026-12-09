import tempfile,unittest
from pathlib import Path
from triage import classify,ingest,review,metrics,evaluate
class Tests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(classify("refund")[0],"billing")
        self.assertEqual(classify("login error")[0],"technical")
        self.assertEqual(classify("hello")[0],"general")
    def test_empty(self):
        with self.assertRaises(ValueError): classify("")
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.sqlite"
            self.assertEqual(ingest("sample.csv",db)["inserted"],3)
            self.assertEqual(ingest("sample.csv",db)["duplicates"],3)
            review(db,"1","billing")
            self.assertEqual(metrics(db)["accuracy"],1)
            with self.assertRaises(ValueError): review(db,"1","billing")
    def test_evaluation(self):
        self.assertEqual(evaluate("evaluation.csv")["correct"],9)
if __name__=="__main__": unittest.main()
