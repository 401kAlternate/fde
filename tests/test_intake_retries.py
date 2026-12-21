import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
import lifecycle as lc
import storage

class IntakeRetryTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=os.path.join(self.tmp.name,"relay.sqlite")
        self.env=patch.dict(os.environ,{"FDE_DB":self.db,"FDE_API_TOKEN":"admin",
            "FDE_INTAKE_TOKEN":"intake","FDE_OPERATOR_TOKEN":"operator",
            "FDE_REPORT_TOKEN":"report","RELAY_SHADOW_ASYNC":"1"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.client=TestClient(app)
        self.addCleanup(self.client.close)
        self.h={"Authorization":"Bearer intake","Idempotency-Key":"crm:123"}

    def post(self,message="refund",headers=None):
        return self.client.post("/v2/cases",headers=self.h if headers is None else headers,
                                json={"message":message})

    def counts(self):
        with closing(storage.connect(self.db)) as c:
            return [c.execute("SELECT count(*) FROM "+table).fetchone()[0] for table
                    in ("cases","intake_receipts","case_events","shadow_jobs","shadow_predictions")]

    def test_retry_after_resolution_returns_original_receipt(self):
        first=self.post()
        self.assertEqual(first.status_code,201)
        self.assertEqual(self.post().json(),first.json())
        key=first.json()["id"]
        lc.approve(self.db,key,"billing","Operator")
        lc.resolve(self.db,key,"Done")
        replay=self.post()
        self.assertEqual(replay.status_code,201)
        self.assertEqual(replay.json(),first.json())
        self.assertEqual(lc.get(self.db,key)["status"],"resolved")
        self.assertEqual(self.counts(),[1,1,3,1,0])

    def test_conflict_no_side_effect_and_auth(self):
        self.assertEqual(self.post().status_code,201)
        self.assertEqual(self.post("different message").status_code,409)
        self.assertEqual(self.post(headers={"Idempotency-Key":"crm:123"}).status_code,401)
        self.assertEqual(self.post(headers={**self.h,"Authorization":"Bearer report"}).status_code,403)
        self.assertEqual(self.post(headers={**self.h,"Idempotency-Key":"bad key"}).status_code,422)
        self.assertEqual(self.counts(),[1,1,1,1,0])

    def test_concurrent_retries_share_one_receipt(self):
        barrier=Barrier(12)
        def retry(_):
            barrier.wait(timeout=10)
            with TestClient(app) as client:
                r=client.post("/v2/cases",headers=self.h,json={"message":"refund"})
                return r.status_code,r.json()
        with ThreadPoolExecutor(max_workers=12) as pool:
            results=list(pool.map(retry,range(12)))
        self.assertTrue(all(status==201 and body==results[0][1] for status,body in results))
        self.assertEqual(self.counts(),[1,1,1,1,0])

    def test_failed_enqueue_does_not_consume_key(self):
        with patch("job_queue.enqueue",side_effect=RuntimeError("injected failure")):
            with self.assertRaises(RuntimeError): self.post()
        self.assertEqual(self.counts(),[0,0,0,0,0])
        self.assertEqual(self.post().status_code,201)
        self.assertEqual(self.counts(),[1,1,1,1,0])

    def test_unkeyed_requests_remain_independent(self):
        h={"Authorization":"Bearer intake"}
        self.assertNotEqual(self.post(headers=h).json()["id"],self.post(headers=h).json()["id"])
        self.assertEqual(self.counts(),[2,0,2,2,0])

    def test_migration_v2_preserves_case_and_job(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            for statement in (*storage.SCHEMA_V1,*storage.SCHEMA_V2): c.execute(statement)
            c.execute("PRAGMA user_version=2")
            c.execute("INSERT INTO cases VALUES(?,?,?,?,?,?,?,?)",("old","refund","billing",None,"pending",None,"old",None))
            import job_queue
            job_queue.enqueue(c,"old","test-model")
        self.assertEqual(self.post().status_code,201)
        self.assertEqual(lc.get(self.db,"old")["message"],"refund")
        self.assertEqual(self.counts(),[2,1,1,2,0])
        with closing(storage.connect(self.db)) as c:
            self.assertEqual(storage.schema_version(c),3)

if __name__=="__main__": unittest.main()
