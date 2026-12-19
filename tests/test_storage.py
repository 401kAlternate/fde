import sqlite3
import tempfile
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier
import lifecycle as lc
import storage

class StorageTest(unittest.TestCase):
    def test_migrate_existing_schema_preserves_data(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"test.sqlite")
            with closing(sqlite3.connect(path)) as c,c:
                c.execute(storage.SCHEMA_V1[0])
                c.execute("INSERT INTO cases VALUES(?,?,?,?,?,?,?,?)",("legacy","refund","billing",None,"pending",None,"2026-12-01",None))
            with closing(lc.connect(path)) as c:
                self.assertEqual(storage.schema_version(c),storage.SCHEMA_VERSION)
                self.assertEqual(c.execute("PRAGMA journal_mode").fetchone()[0],"wal")
                self.assertEqual(c.execute("PRAGMA synchronous").fetchone()[0],2)
                self.assertEqual(c.execute("SELECT message FROM cases WHERE id='legacy'").fetchone()[0],"refund")
                self.assertIn("cases_status_created",[r[1] for r in c.execute("PRAGMA index_list(cases)")])
            self.assertEqual(lc.approve(path,"legacy","billing","Operator")["status"],"routed")
            self.assertEqual(lc.resolve(path,"legacy","Done")["status"],"resolved")

    def test_newer_schema_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"test.sqlite")
            with closing(sqlite3.connect(path)) as c,c:
                c.execute("PRAGMA user_version=999")
            with self.assertRaises(RuntimeError): lc.connect(path)

    def test_concurrent_cold_start(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"test.sqlite")
            barrier=Barrier(8)
            def create(i):
                barrier.wait(timeout=10)
                return lc.intake(path,str(i),"refund")["status"]
            with ThreadPoolExecutor(max_workers=8) as pool:
                self.assertEqual(list(pool.map(create,range(8))),["pending"]*8)
            with closing(lc.connect(path)) as c:
                self.assertEqual(storage.schema_version(c),storage.SCHEMA_VERSION)
                self.assertEqual(c.execute("SELECT count(*) FROM case_events").fetchone()[0],8)

    def test_competing_review_and_resolution_commit_once(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"test.sqlite")
            lc.intake(path,"a","refund")
            def race(function,*args):
                barrier=Barrier(8)
                def compete(_):
                    barrier.wait(timeout=10)
                    try:
                        return function(path,"a",*args)["status"]
                    except ValueError:
                        return "conflict"
                with ThreadPoolExecutor(max_workers=8) as pool:
                    return list(pool.map(compete,range(8)))
            self.assertEqual(race(lc.approve,"billing","Operator").count("routed"),1)
            self.assertEqual(race(lc.resolve,"Done").count("resolved"),1)
            with closing(lc.connect(path)) as c:
                self.assertEqual(c.execute("SELECT count(*) FROM notification_outbox").fetchone()[0],1)
                self.assertEqual(c.execute("SELECT count(*) FROM review_decisions").fetchone()[0],1)
                self.assertEqual([r[0] for r in c.execute("SELECT action FROM case_events ORDER BY event_id")],["intake","approved","resolved"])
