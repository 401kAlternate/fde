import contextlib
import csv
import io
import json
import os
from pathlib import Path
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import uvicorn

import batch_intake as batch
import lifecycle as lc
from api import app


def export(rows):
    f = io.StringIO(newline="")
    w = csv.writer(f)
    w.writerow(["ticket_id", "message"])
    w.writerows(rows)
    return f.getvalue().encode()


class BatchPreflightTest(unittest.TestCase):
    def test_exact_duplicates_and_quoted_multiline(self):
        data = export([("A-1", "Refund, please\nThanks"), ("A-1", "Refund, please\nThanks"), ("B-2", "Login error")])
        plan = batch.preflight(b"\xef\xbb\xbf" + data, "service-desk")
        self.assertEqual(plan.preview(), {"valid": True, "records": 3,
            "unique_records": 2, "exact_duplicates": 1, "errors": []})
        self.assertEqual(plan.entries[0].message, "Refund, please\nThanks")
        self.assertEqual(plan.entries[0].key, "csv:service-desk:A-1")

    def test_invalid_export_no_submission(self):
        invalid = [
            export([("A", "refund"), ("A", "different")]),
            export([("A", " ")]), export([("bad id", "refund")]),
            export([("A", "x"*10001)]), b"wrong,message\nA,test",
            b"ticket_id,message\nA,\"broken", b"\xff", b"ticket_id,message\n",
            b"x"*(batch.MAX_BYTES+1), export([(str(i),"x") for i in range(batch.MAX_ROWS+1)]),
        ]
        for data in invalid:
            with self.subTest(size=len(data)):
                plan = batch.preflight(data, "desk")
                self.assertFalse(plan.preview()["valid"])
                report = batch.execute(plan, lambda _: self.fail("No writes on invalid input"))
                self.assertEqual(report["results"], [])
        self.assertFalse(batch.preflight(export([("A","test")]),"bad:namespace").preview()["valid"])

    def test_cli_preview_token_free_and_redacts_messages(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"export.csv"
            p.write_bytes(export([("A","SECRET MESSAGE SYNTHETIC")]))
            out = io.StringIO()
            with contextlib.redirect_stdout(out), patch("batch_intake.http_submit",side_effect=AssertionError("must not submit")):
                self.assertEqual(batch.main([str(p),"--source","desk"]),0)
            self.assertNotIn("SECRET MESSAGE",out.getvalue())
            self.assertEqual(json.loads(out.getvalue())["unique_records"],1)

    def test_target_restriction(self):
        for url in ["https://example.com", "http://localhost:8000", "http://127.0.0.1:8000/path",
                    "http://127.0.0.1:8000?x=1", "http://u:p@127.0.0.1:8000"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                batch.loopback_endpoint(url)
        self.assertEqual(batch.loopback_endpoint("http://127.0.0.1:8000/"),"http://127.0.0.1:8000/v2/cases")

    def test_report_duplicate_and_authorization_halt(self):
        plan=batch.preflight(export([("A","same"),("A","same"),("B","test")]),"desk")
        def denied(_):
            raise batch.SubmitFailure("rejected","authorization_failed",stop=True)
        report=batch.execute(plan,denied)
        self.assertFalse(report["complete"])
        self.assertEqual([r["status"] for r in report["results"]],
                         ["rejected","duplicate_in_file","not_attempted"])
        self.assertNotIn("same",json.dumps(report))

    def test_local_import_and_replay(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"RELAY_SHADOW_ASYNC":"0"}):
            db=str(Path(d)/"local.sqlite")
            plan=batch.preflight(export([("A","refund"),("B","login error")]),"desk")
            one=batch.execute(plan,batch.local_submit(db))
            self.assertTrue(one["complete"])
            lc.approve(db,one["results"][0]["case_id"],"billing","Test operator")
            two=batch.execute(plan,batch.local_submit(db))
            self.assertEqual(one,two)
            self.assertEqual(lc.summary(db)["routed"],1)
            self.assertEqual(lc.summary(db)["pending"],1)


class BatchHttpTest(unittest.TestCase):
    def test_actual_loopback_api_recovery_and_conflict(self):
        """Commit a request, discard its acknowledgment, then reconcile by replay."""
        with tempfile.TemporaryDirectory() as d, socket.socket() as sock, patch.dict(os.environ, {
            "FDE_DB":str(Path(d)/"pilot.sqlite"),"FDE_API_TOKEN":"","FDE_INTAKE_TOKEN":"intake-test",
            "FDE_OPERATOR_TOKEN":"operator-test","FDE_REPORT_TOKEN":"report-test","RELAY_SHADOW_ASYNC":"1"
        }):
            db=os.environ["FDE_DB"]
            sock.bind(("127.0.0.1",0)); sock.listen(128)
            address=f"http://127.0.0.1:{sock.getsockname()[1]}"
            server=uvicorn.Server(uvicorn.Config(app,log_level="critical",access_log=False,loop="asyncio"))
            thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
            thread.start()
            try:
                deadline=time.monotonic()+10
                while not server.started and thread.is_alive() and time.monotonic()<deadline:
                    time.sleep(.01)
                self.assertTrue(server.started)
                submit=batch.http_submit(address,"intake-test")
                plan=batch.preflight(export([("A","refund"),("B","login error"),("A","refund"),("C","general question")]),"desk")
                receipts={}
                def dropped(entry):
                    key=submit(entry)
                    receipts[entry.record]=key
                    if entry.record==2:
                        raise batch.SubmitFailure("unknown","injected_discarded_receipt")
                    return key
                first=batch.execute(plan,dropped)
                self.assertFalse(first["complete"])
                self.assertEqual(first["acknowledged"],2)
                self.assertEqual(first["results"][1]["status"],"unknown")
                case=receipts[1]
                lc.approve(db,case,"billing","Test operator")
                lc.resolve(db,case,"Synthetic resolution")
                second=batch.execute(plan,submit)
                self.assertTrue(second["complete"])
                self.assertEqual(second["acknowledged"],3)
                self.assertEqual(second["results"][1]["case_id"],receipts[2])
                self.assertEqual(second["results"][2]["case_id"],case)
                conflict=batch.execute(batch.preflight(export([("A","changed")]),"desk"),submit)
                self.assertEqual(conflict["results"][0]["status"],"conflict")
                denied=batch.execute(plan,batch.http_submit(address,"invalid-token"))
                self.assertEqual(denied["results"][0]["status"],"rejected")
                self.assertEqual(denied["results"][1]["status"],"not_attempted")
                with contextlib.closing(lc.connect(db)) as con:
                    counts={table:con.execute("SELECT count(*) FROM "+table).fetchone()[0]
                            for table in ("cases","intake_receipts","shadow_jobs","case_events","notification_outbox")}
                    self.assertEqual(counts,{"cases":3,"intake_receipts":3,"shadow_jobs":3,"case_events":5,"notification_outbox":1})
                    self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0],"ok")
                self.assertEqual(lc.get(db,case)["status"],"resolved")
                self.assertNotIn("refund",json.dumps(second))
            finally:
                server.should_exit=True
                thread.join(timeout=10)
                self.assertFalse(thread.is_alive())

if __name__=="__main__":
    unittest.main()
