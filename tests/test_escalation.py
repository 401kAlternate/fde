import unittest,tempfile,os
from datetime import datetime,timedelta
import lifecycle as lc
import escalation

class EscalationTest(unittest.TestCase):
    def test_scan(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"test.sqlite")
            case=lc.intake(db,"a","refund")
            start=datetime.fromisoformat(case["created"])
            self.assertEqual(escalation.scan(db,24,start+timedelta(hours=24)),0)
            self.assertEqual(escalation.scan(db,24,start+timedelta(hours=25)),1)
            self.assertEqual(escalation.scan(db,24,start+timedelta(hours=26)),0)
            lc.approve(db,"a","billing","Operator")
            lc.resolve(db,"a","Done")
            self.assertEqual(escalation.queue(db)[0]["status"],"resolved")
            self.assertEqual(escalation.scan(db,24,start+timedelta(hours=27)),0)
