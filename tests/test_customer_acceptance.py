import unittest,tempfile,os
from datetime import datetime,timedelta
from contextlib import closing
import lifecycle as lc
import escalation,delivery,crm_sync

class CustomerAcceptance(unittest.TestCase):
    def test_customer_journey(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"pilot.sqlite")
            for key,message in [("a","refund"),("b","login error"),("c","order status")]:
                lc.intake(db,key,message)
            start=datetime.fromisoformat(lc.get(db,"a")["created"])
            self.assertEqual(escalation.scan(db,24,start+timedelta(hours=25)),3)
            for key,category in [("a","billing"),("b","technical"),("c","general")]:
                lc.approve(db,key,category,"Pilot operator")
                lc.resolve(db,key,"Synthetic resolution")
                self.assertEqual(delivery.deliver(db,key,lambda payload: None),"accepted")
                self.assertEqual(crm_sync.sync(db,key,lambda payload: "crm-"+payload["case_id"]),"crm-"+key)
            self.assertEqual(lc.summary(db)["resolved"],3)
            self.assertEqual(len(delivery.receipts(db)),3)
            self.assertEqual(len([r for r in crm_sync.records(db) if r["external_id"]]),3)
            self.assertTrue(all(r["status"]=="resolved" for r in escalation.queue(db)))
            with closing(lc.connect(db)) as c:
                self.assertEqual(c.execute("SELECT count(*) FROM case_events").fetchone()[0],9)
