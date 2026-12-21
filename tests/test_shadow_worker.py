import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import Mock,patch
from threading import Barrier
import candidate_classifier as candidate
import job_queue as q
import lifecycle as lc
import shadow_worker as worker
import storage

class ShadowWorkerTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=os.path.join(self.tmp.name,"test.sqlite")

    def enqueue(self,key="a"):
        lc.intake(self.db,key,"refund",async_shadow=True)
        return q.records(self.db,key)[0]["available_at"]

    def test_migration_v1_preserves_existing_prediction(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            for statement in storage.SCHEMA_V1:
                c.execute(statement)
            c.execute("PRAGMA user_version=1")
            c.execute("INSERT INTO cases VALUES(?,?,?,?,?,?,?,?)",("legacy","refund","billing",None,"pending",None,"old",None))
            c.execute("INSERT INTO shadow_predictions VALUES(?,?,?,?,?,?)",("legacy",candidate.VERSION,"billing",.1,"standard_review","old"))
        self.assertEqual(lc.shadow_predictions(self.db,"legacy")[0]["category"],"billing")
        self.assertEqual(q.records(self.db,"legacy"),[])
        self.enqueue("new")
        with closing(storage.connect(self.db)) as c:
            self.assertEqual(storage.schema_version(c),storage.SCHEMA_VERSION)

    def test_atomic_enqueue_and_no_duplicate(self):
        self.enqueue()
        self.assertEqual(lc.shadow_predictions(self.db,"a"),[])
        self.assertEqual(q.summary(self.db)["queued"],1)
        with self.assertRaises(sqlite3.IntegrityError): self.enqueue()
        self.assertEqual(q.summary(self.db)["queued"],1)
        with closing(storage.connect(self.db)) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM case_events").fetchone()[0],1)

    def test_enqueue_failure_rolls_back_case_and_event(self):
        with patch("job_queue.enqueue",side_effect=RuntimeError("injected failure")):
            with self.assertRaises(RuntimeError):
                lc.intake(self.db,"a","refund",async_shadow=True)
        with closing(lc.connect(self.db)) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM cases").fetchone()[0],0)
            self.assertEqual(c.execute("SELECT count(*) FROM case_events").fetchone()[0],0)
        self.assertEqual(q.summary(self.db)["queued"],0)

    def test_competing_workers_only_one_claim(self):
        t=self.enqueue()
        barrier=Barrier(8)
        def compete(_):
            barrier.wait(timeout=5)
            return q.claim(self.db,now=t)
        with ThreadPoolExecutor(max_workers=8) as pool:
            claims=[r for r in pool.map(compete,range(8)) if r]
        self.assertEqual(len(claims),1)
        self.assertEqual(claims[0]["attempts"],1)
        self.assertNotIn("lease_token",q.records(self.db,"a")[0])

    def test_expired_worker_cannot_publish_after_reclaim(self):
        t=self.enqueue()
        first=q.claim(self.db,now=t,lease_seconds=1)
        second=q.claim(self.db,now=t+2,lease_seconds=5)
        self.assertNotEqual(first["lease_token"],second["lease_token"])
        result=candidate.predict("refund")
        self.assertFalse(q.complete(self.db,first,result,now=t+2))
        self.assertEqual(q.fail(self.db,first,now=t+2),"stale")
        self.assertTrue(q.complete(self.db,second,result,now=t+3))
        self.assertFalse(q.complete(self.db,second,result,now=t+3))
        self.assertEqual(len(lc.shadow_predictions(self.db,"a")),1)
        self.assertEqual(q.records(self.db,"a")[0]["attempts"],2)

    def test_retry_backoff_and_dead_letter(self):
        t=self.enqueue()
        broken=Mock(side_effect=RuntimeError("never store this private exception"))
        self.assertEqual(worker.run_once(self.db,broken,clock=lambda:t),"retry")
        self.assertEqual(worker.run_once(self.db,broken,clock=lambda:t+.5),"idle")
        self.assertEqual(worker.run_once(self.db,broken,clock=lambda:t+1),"retry")
        self.assertEqual(worker.run_once(self.db,broken,clock=lambda:t+2),"idle")
        self.assertEqual(worker.run_once(self.db,broken,clock=lambda:t+3),"dead")
        self.assertEqual(worker.run_once(self.db,broken,clock=lambda:t+99),"idle")
        self.assertEqual(broken.call_count,3)
        row=q.records(self.db,"a")[0]
        self.assertEqual((row["status"],row["attempts"],row["last_error"]),("dead",3,"inference_failed"))
        self.assertNotIn("private exception",repr(row))
        self.assertEqual(lc.shadow_predictions(self.db,"a"),[])

    def test_final_expired_lease_becomes_dead(self):
        t=self.enqueue()
        for i in range(3):
            self.assertEqual(q.claim(self.db,now=t+2*i,lease_seconds=1)["attempts"],i+1)
        self.assertIsNone(q.claim(self.db,now=t+6))
        row=q.records(self.db,"a")[0]
        self.assertEqual((row["status"],row["last_error"]),("dead","lease_expired"))

    def test_manual_review_does_not_wait_for_async_inference(self):
        t=self.enqueue()
        lc.approve(self.db,"a","general","Operator")
        lc.resolve(self.db,"a","Done")
        self.assertEqual(worker.run_once(self.db,clock=lambda:t),"succeeded")
        self.assertEqual(lc.get(self.db,"a")["category"],"general")
        self.assertEqual(lc.get(self.db,"a")["status"],"resolved")
        self.assertEqual(lc.shadow_predictions(self.db,"a")[0]["category"],"billing")

    def test_process_exit_recovery(self):
        self.enqueue()
        # Claim and exit without completion or cleanup, like a killed process.
        subprocess.run([sys.executable,"-c","import sys,os,job_queue; assert job_queue.claim(sys.argv[1],lease_seconds=1); os._exit(0)",self.db],
                       check=True,timeout=20)
        self.assertEqual(q.records(self.db,"a")[0]["status"],"running")
        time.sleep(1.1)
        p=subprocess.run([sys.executable,"shadow_worker.py","--db",self.db,"--once"],check=True,capture_output=True,text=True,timeout=20)
        self.assertIn('"succeeded": 1',p.stdout)
        self.assertEqual(q.records(self.db,"a")[0]["attempts"],2)
        self.assertEqual(len(lc.shadow_predictions(self.db,"a")),1)

    def test_default_synchronous_path_unchanged(self):
        with patch.dict(os.environ,{"RELAY_SHADOW_ASYNC":"0"}):
            lc.intake(self.db,"a","refund")
        self.assertEqual(q.records(self.db,"a"),[])
        self.assertEqual(len(lc.shadow_predictions(self.db,"a")),1)
