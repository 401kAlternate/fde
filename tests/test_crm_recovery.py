import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Event
from unittest.mock import patch

import crm_sync as crm
import lifecycle as lc
import crm_recovery_demo


class CRMRecoveryTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = str(Path(root.name) / "relay.sqlite")
        self.create("a")

    def create(self, key):
        lc.intake(self.path, key, "refund")
        lc.approve(self.path, key, "billing")
        lc.resolve(self.path, key, "Synthetic resolution")

    def state(self, key="a"):
        return next(r for r in crm.records(self.path) if r["id"] == key)

    def lost(self, _):
        raise TimeoutError("sensitive failure detail")

    def verify(self, outcome, external=None, *, key="a", attempt=1, prior="unknown", stopped=True):
        return crm.reconcile(self.path, key, attempt, prior, outcome, "synthetic-ledger",
                             external_id=external, sender_stopped=stopped)

    def test_ambiguous_receipt_and_stale_verification(self):
        with self.assertRaisesRegex(crm.SyncBlocked, "uncertain"):
            crm.sync(self.path, "a", self.lost)
        self.assertEqual(self.state()["state"],"review_required")
        with self.assertRaises(crm.SyncBlocked):
            crm.sync(self.path, "a", lambda _: self.fail("blind retry called receiver"))
        with self.assertRaises(ValueError):
            self.verify("received","crm-1",stopped=False)
        with self.assertRaises(ValueError):
            self.verify("received",None)
        self.assertEqual(self.verify("received","crm-1"),"accepted")
        self.assertEqual(crm.sync(self.path,"a",lambda _: self.fail("receipt was not reused")),"crm-1")
        with self.assertRaises(ValueError):
            self.verify("not_received")
        self.assertEqual(len(crm.reconciliations(self.path)),1)
        self.assertEqual(self.state()["state"],"synced")
        self.assertNotIn("sensitive failure detail",str(crm.attempts(self.path)))

    def test_known_absence_and_exhaustion(self):
        for attempt in range(1,4):
            with self.assertRaises(crm.SyncBlocked):
                crm.sync(self.path,"a",self.lost)
            self.assertEqual(self.verify("not_received",attempt=attempt),"not_sent")
        self.assertEqual(self.state()["state"],"retry_exhausted")
        with self.assertRaisesRegex(crm.SyncBlocked,"limit"):
            crm.sync(self.path,"a",lambda _: self.fail("exhausted retry sent"))
        self.assertEqual(len(crm.attempts(self.path)),3)

    def test_known_not_sent(self):
        def absent(_):
            raise crm.NotSent("no I/O")
        with self.assertRaisesRegex(crm.SyncBlocked,"definitely not sent"):
            crm.sync(self.path,"a",absent)
        self.assertTrue(self.state()["retry_eligible"])
        self.assertEqual(crm.sync(self.path,"a",lambda _: "crm-1"),"crm-1")
        self.assertEqual({x["status"] for x in crm.attempts(self.path)},{"not_sent","accepted"})

    def test_invalid_config_certifies_no_send(self):
        with patch.dict("os.environ", {"RELAY_CRM_URL":"http://invalid.example"}), \
             patch("urllib.request.build_opener",side_effect=AssertionError("Unexpected connection")):
            with self.assertRaisesRegex(crm.SyncBlocked,"definitely not sent"):
                crm.sync(self.path,"a")
        self.assertTrue(self.state()["retry_eligible"])

    def test_interrupted_sender_and_recovery(self):
        def crash(_):
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            crm.sync(self.path,"a",crash)
        self.assertEqual(self.state()["attempt_status"],"in_progress")
        with self.assertRaises(ValueError):
            crm.sync(self.path,"a",lambda _: self.fail("blind resend"))
        self.assertEqual(self.verify("not_received",prior="in_progress"),"not_sent")
        self.assertEqual(crm.sync(self.path,"a",lambda _: "crm-restored"),"crm-restored")

    def test_concurrent_single_transport(self):
        entered,release=Event(),Event()
        calls=[]
        def transport(payload):
            calls.append(payload)
            entered.set()
            if not release.wait(5):
                raise TimeoutError()
            return "crm-1"
        def rival():
            with self.assertRaises(crm.SyncBlocked):
                crm.sync(self.path,"a",transport)
        with ThreadPoolExecutor(max_workers=12) as pool:
            first=pool.submit(crm.sync,self.path,"a",transport)
            try:
                self.assertTrue(entered.wait(5))
                futures=[pool.submit(rival) for _ in range(11)]
                for f in futures: f.result(timeout=5)
            finally:
                release.set()
            self.assertEqual(first.result(timeout=5),"crm-1")
        self.assertEqual(len(calls),1)
        self.assertEqual(len(crm.attempts(self.path)),1)

    def test_malformed_external_id_and_conflict(self):
        with self.assertRaises(crm.SyncBlocked):
            crm.sync(self.path,"a",lambda _: "\n")
        self.assertEqual(self.state()["state"],"review_required")
        self.assertEqual(self.verify("not_received"),"not_sent")
        self.assertEqual(crm.sync(self.path,"a",lambda _: "shared"),"shared")
        self.create("b")
        with self.assertRaises(crm.SyncBlocked):
            crm.sync(self.path,"b",lambda _: "shared")
        with self.assertRaisesRegex(ValueError,"associated"):
            self.verify("received","shared",key="b")
        self.assertEqual(self.state("b")["state"],"review_required")
        self.assertEqual(self.verify("received","unique",key="b"),"accepted")

    def test_legacy_receipt_preserved(self):
        with closing(lc.connect(self.path)) as c,c:
            c.execute("CREATE TABLE crm_sync (case_id TEXT PRIMARY KEY, external_id TEXT NOT NULL, synced_at TEXT NOT NULL)")
            c.execute("INSERT INTO crm_sync VALUES('a','legacy-1','old')")
        self.assertEqual(crm.sync(self.path,"a",lambda _: self.fail("legacy receipt resent")),"legacy-1")
        self.assertEqual(self.state()["state"],"synced")
        self.assertEqual(crm.attempts(self.path),[])

    def test_real_http_disconnect_drill(self):
        result=crm_recovery_demo.run(groups=2)
        self.assertTrue(result["passed"],result)
        self.assertEqual(result["final_receiver_records"],10)
        self.assertEqual(result["http_requests"],12)


if __name__=="__main__":
    unittest.main()
