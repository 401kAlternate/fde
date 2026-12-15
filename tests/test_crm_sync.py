import unittest,tempfile,os
import lifecycle as lc
import crm_sync

class CRMTest(unittest.TestCase):
    def test_sync(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"test.sqlite")
            lc.intake(db,"a","refund")
            calls=[]
            def send(payload):
                calls.append(payload)
                return "crm-1"
            with self.assertRaises(ValueError): crm_sync.sync(db,"a",send)
            lc.approve(db,"a","billing")
            lc.resolve(db,"a","Done")
            self.assertIsNone(crm_sync.records(db)[0]["external_id"])
            self.assertEqual(crm_sync.sync(db,"a",send),"crm-1")
            self.assertEqual(crm_sync.sync(db,"a",send),"crm-1")
            self.assertEqual(len(calls),1)
            self.assertEqual(set(calls[0]),{"case_id","category","resolved_at"})
            self.assertEqual(crm_sync.records(db)[0]["external_id"],"crm-1")
