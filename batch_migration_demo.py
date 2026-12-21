"""Reproducible synthetic cutover rehearsal using actual local HTTP and SQLite."""
import csv
import io
import json
import os
import secrets
import socket
import tempfile
import threading
import time
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import uvicorn
import batch_intake as batch
import lifecycle as lc
from api import app


def run():
    unique, duplicates = 900, 100
    messages = ("Please refund my payment.", "Login error on my account.", "Where is the support guide?")
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(["ticket_id", "message"])
    for n in range(unique + duplicates):
        original = n % unique
        writer.writerow([f"SIM-{original:04}", messages[original % len(messages)]])
    plan = batch.preflight(buffer.getvalue().encode(), "synthetic-cutover")
    intake = secrets.token_urlsafe(24)
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock, patch.dict(os.environ, {
        "FDE_DB": str(Path(tmp)/"cutover.sqlite"), "FDE_API_TOKEN": "", "FDE_INTAKE_TOKEN": intake,
        "FDE_OPERATOR_TOKEN": "", "FDE_REPORT_TOKEN": "", "RELAY_SHADOW_ASYNC": "1"
    }):
        db = os.environ["FDE_DB"]
        sock.bind(("127.0.0.1", 0)); sock.listen(128)
        address = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="critical", access_log=False, loop="asyncio"))
        thread = threading.Thread(target=server.run, kwargs={"sockets":[sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(.01)
            if not server.started:
                raise RuntimeError("Local API startup failed")
            submit = batch.http_submit(address, intake)
            committed = {}
            def discard_receipt(entry):
                case_id = submit(entry)
                committed[entry.record] = case_id
                if entry.record % 50 == 0:
                    raise batch.SubmitFailure("unknown", "injected_discarded_receipt")
                return case_id
            start = time.perf_counter()
            first = batch.execute(plan, discard_receipt)
            first_seconds = time.perf_counter() - start
            sample = committed[1]
            lc.approve(db, sample, "billing", "Synthetic migration operator")
            lc.resolve(db, sample, "Synthetic handover resolution")
            start = time.perf_counter()
            replay = batch.execute(plan, submit)
            replay_seconds = time.perf_counter() - start
            conflicted = batch.preflight(b"ticket_id,message\nSIM-0000,Changed payload\n", "synthetic-cutover")
            conflict = batch.execute(conflicted, submit)["results"][0]["status"]
            reconciled = all(committed.get(row["record"]) == row.get("case_id")
                             for row in replay["results"] if row["status"] == "acknowledged")
            with closing(lc.connect(db)) as con:
                counts = {table:con.execute("SELECT count(*) FROM "+table).fetchone()[0]
                          for table in ("cases","intake_receipts","shadow_jobs","case_events",
                                        "notification_outbox","review_decisions")}
                integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
            check = {"preflight_valid": plan.preview()["valid"],
                     "received_expected_acknowledgments": first["acknowledged"] == 882,
                     "replay_all_acknowledged": replay["complete"] and replay["acknowledged"] == unique,
                     "same_case_ids_after_replay": reconciled,
                     "conflict_rejected": conflict == "conflict",
                     "resolved_case_preserved": lc.get(db,sample)["status"] == "resolved",
                     "exact_database_counts": counts == {"cases":900,"intake_receipts":900,
                         "shadow_jobs":900,"case_events":902,"notification_outbox":1,"review_decisions":1},
                     "sqlite_integrity": integrity == "ok"}
            return {"scope":"Synthetic local loopback HTTP; injected client receipt discard after successful response, not a real network outage or customer deployment.",
                    "input":plan.preview(), "first_acknowledged":first["acknowledged"],
                    "first_unknown":sum(r["status"]=="unknown" for r in first["results"]),
                    "replay_acknowledged":replay["acknowledged"],"first_seconds":round(first_seconds,3),
                    "replay_seconds":round(replay_seconds,3), "database_counts":counts,
                    "integrity":integrity,"checks":check,"passed":all(check.values())}
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if thread.is_alive():
                raise RuntimeError("Local API shutdown failed")


if __name__ == "__main__":
    result=run()
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["passed"] else 1)
