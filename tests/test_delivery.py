import tempfile,os,unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from contextlib import closing
import lifecycle as lc
import delivery

class DeliveryTest(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db=os.path.join(self.directory.name,"test.sqlite")
        lc.intake(self.db,"a","refund")
        lc.approve(self.db,"a","billing")
        lc.resolve(self.db,"a","Done")

    def reconcile(self,outcome,prior="unknown",attempt=1):
        return delivery.reconcile(self.db,"a",attempt,prior,outcome,"receiver-check-001",sender_stopped=True)

    def test_retry_known_not_sent(self):
        def fail(payload): raise delivery.NotSent()
        self.assertEqual(delivery.deliver(self.db,"a",fail),"not_sent")
        sent=[]
        self.assertEqual(delivery.deliver(self.db,"a",sent.append),"accepted")
        self.assertEqual(sent,[{"case_id":"a","resolution":"Done"}])
        with self.assertRaises(ValueError): delivery.deliver(self.db,"a",sent.append)
        self.assertEqual(len(delivery.receipts(self.db)),2)

    def test_limit(self):
        def fail(payload): raise delivery.NotSent()
        for _ in range(3): self.assertEqual(delivery.deliver(self.db,"a",fail),"not_sent")
        with self.assertRaises(ValueError): delivery.deliver(self.db,"a",fail)

    def test_receiver_accepted_response_lost(self):
        received={}
        def receiver(payload):
            received.setdefault(payload["case_id"],payload)
            raise TimeoutError("response lost")
        self.assertEqual(delivery.deliver(self.db,"a",receiver),"unknown")
        with self.assertRaises(ValueError): delivery.deliver(self.db,"a",receiver)
        self.assertEqual(len(delivery.unresolved(self.db)),1)
        self.assertIn("a",received)
        self.assertEqual(self.reconcile("received"),"accepted")
        self.assertEqual(delivery.unresolved(self.db),[])
        self.assertEqual(len(delivery.reconciliation_history(self.db)),1)
        with self.assertRaises(ValueError): delivery.deliver(self.db,"a",receiver)
        with self.assertRaises(ValueError): self.reconcile("not_received")
        self.assertEqual(len(received),1)

    def test_timeout_before_receiver_verified_absent(self):
        def timeout(payload): raise TimeoutError()
        self.assertEqual(delivery.deliver(self.db,"a",timeout),"unknown")
        with self.assertRaises(ValueError): delivery.deliver(self.db,"a",timeout)
        self.assertEqual(self.reconcile("not_received"),"not_sent")
        self.assertEqual(delivery.deliver(self.db,"a",lambda payload: None),"accepted")
        self.assertEqual(len(delivery.receipts(self.db)),2)

    def test_interrupted_sender_reopen_database(self):
        def interrupted(payload): raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt): delivery.deliver(self.db,"a",interrupted)
        self.assertEqual(delivery.unresolved(self.db)[0]["status"],"in_progress")
        with self.assertRaises(ValueError): delivery.deliver(self.db,"a",lambda p: None)
        with self.assertRaises(ValueError):
            delivery.reconcile(self.db,"a",1,"in_progress","not_received","check")
        self.assertEqual(self.reconcile("not_received","in_progress"),"not_sent")
        self.assertEqual(delivery.deliver(self.db,"a",lambda p: None),"accepted")

    def test_legacy_failure_is_uncertain(self):
        with closing(delivery.connect(self.db)) as c,c:
            c.execute("INSERT INTO delivery_attempts VALUES(?,?,?,?)",("a",1,"failed",lc.now()))
        with self.assertRaises(ValueError): delivery.deliver(self.db,"a",lambda p: None)
        self.assertEqual(self.reconcile("received","failed"),"accepted")
        self.assertEqual(delivery.reconciliation_history(self.db)[0]["prior_status"],"failed")

    def test_reconcile_validation_and_stale_attempt(self):
        def timeout(payload): raise TimeoutError()
        delivery.deliver(self.db,"a",timeout)
        for args in [(2,"unknown","received","check"),(1,"in_progress","received","check"),
                     (1,"unknown","guess","check"),(1,"unknown","received"," ")]:
            with self.assertRaises(ValueError):
                delivery.reconcile(self.db,"a",*args,sender_stopped=True)
        self.assertEqual(delivery.unresolved(self.db)[0]["status"],"unknown")
        self.assertEqual(delivery.reconciliation_history(self.db),[])

    def test_parallel_duplicate_is_blocked(self):
        entered,release=Event(),Event()
        sent=[]
        def transport(payload):
            sent.append(payload)
            entered.set()
            if not release.wait(5): raise TimeoutError()
        with ThreadPoolExecutor(max_workers=2) as pool:
            future=pool.submit(delivery.deliver,self.db,"a",transport)
            try:
                self.assertTrue(entered.wait(5))
                with self.assertRaises(ValueError): delivery.deliver(self.db,"a",transport)
            finally:
                release.set()
            self.assertEqual(future.result(timeout=5),"accepted")
        self.assertEqual(len(sent),1)

    def test_reconciliation_does_not_reset_retry_budget(self):
        def timeout(payload): raise TimeoutError()
        for attempt in range(1,4):
            self.assertEqual(delivery.deliver(self.db,"a",timeout),"unknown")
            self.assertEqual(self.reconcile("not_received",attempt=attempt),"not_sent")
        with self.assertRaises(ValueError): delivery.deliver(self.db,"a",lambda p: None)
        self.assertEqual(len(delivery.reconciliation_history(self.db)),3)
