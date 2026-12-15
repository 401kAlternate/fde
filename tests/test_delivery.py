import tempfile,os,unittest
import lifecycle as lc
import delivery

class DeliveryTest(unittest.TestCase):
    def test_retry(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"test.sqlite")
            lc.intake(db,"a","refund")
            lc.approve(db,"a","billing")
            lc.resolve(db,"a","Done")
            def fail(payload): raise TimeoutError()
            self.assertEqual(delivery.deliver(db,"a",fail),"failed")
            sent=[]
            self.assertEqual(delivery.deliver(db,"a",sent.append),"accepted")
            self.assertEqual(sent,[{"case_id":"a","resolution":"Done"}])
            with self.assertRaises(ValueError): delivery.deliver(db,"a",sent.append)
            self.assertEqual(len(delivery.receipts(db)),2)
    def test_limit(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"test.sqlite")
            lc.intake(db,"a","refund")
            lc.approve(db,"a","billing")
            lc.resolve(db,"a","Done")
            def fail(payload): raise TimeoutError()
            for _ in range(3): self.assertEqual(delivery.deliver(db,"a",fail),"failed")
            with self.assertRaises(ValueError): delivery.deliver(db,"a",fail)
