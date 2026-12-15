import unittest,tempfile,os
from contextlib import closing
import lifecycle as lc

class AuditTest(unittest.TestCase):
    def test_events(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"test.sqlite")
            lc.intake(db,"a","refund")
            with self.assertRaises(ValueError): lc.resolve(db,"a","Done")
            lc.approve(db,"a","billing","Operator")
            lc.resolve(db,"a","Done")
            with closing(lc.connect(db)) as c:
                self.assertEqual([r[0] for r in c.execute("SELECT action FROM case_events ORDER BY event_id")],["intake","approved","resolved"])
