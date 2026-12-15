import unittest,tempfile,os
from contextlib import closing
import lifecycle as lc

class AssignmentTest(unittest.TestCase):
    def test_assignment(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"cases.sqlite")
            lc.intake(db,"a","refund")
            with self.assertRaises(ValueError):
                lc.approve(db,"a","billing"," ")
            self.assertEqual(lc.get(db,"a")["status"],"pending")
            lc.approve(db,"a","billing","Operator A")
            with closing(lc.connect(db)) as c:
                self.assertEqual(c.execute("SELECT owner FROM assignments WHERE case_id='a'").fetchone()[0],"Operator A")
            lc.resolve(db,"a","Done")
            self.assertEqual(lc.get(db,"a")["status"],"resolved")
