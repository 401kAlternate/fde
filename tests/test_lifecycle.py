import unittest, tempfile, os, sqlite3
import lifecycle as lc
class LifecycleTest(unittest.TestCase):
    def test_full_journey(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"pilot.sqlite")
            self.assertEqual(lc.intake(db,"1","Please refund me")["status"],"pending")
            with self.assertRaises(ValueError): lc.resolve(db,"1","Done")
            with self.assertRaises(sqlite3.IntegrityError): lc.intake(db,"1","Duplicate")
            self.assertEqual(lc.approve(db,"1","billing")["status"],"routed")
            self.assertEqual(lc.resolve(db,"1","Refund approved")["status"],"resolved")
            with self.assertRaises(ValueError): lc.resolve(db,"1","Again")
            self.assertEqual(lc.summary(db),{"pending":0,"routed":0,"resolved":1,"notifications_queued":1})
if __name__=="__main__": unittest.main()
