"""Reproduce a CRM outage over real loopback HTTP and separate SQLite stores.

The receiver deliberately closes connections before/after committing. No
production provider, credential, or user data is involved. The test-only
transport is hard-coded to the server's ephemeral localhost port.
"""
import argparse
import json
import socket
import sqlite3
import threading
import time
import urllib.request
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

import crm_sync
import lifecycle as lc


def run(groups=20):
    if not 1 <= groups <= 100:
        raise ValueError("groups must be 1–100")
    n = groups * 5
    with TemporaryDirectory(prefix="relay-crm-recovery-") as root:
        db = str(Path(root) / "relay.sqlite")
        remote = str(Path(root) / "receiver.sqlite")
        with closing(sqlite3.connect(remote)) as c, c:
            # Deliberately no unique case_id constraint: duplicate sends would
            # be observable rather than silently deduplicated by the receiver.
            c.execute("CREATE TABLE receipts (id INTEGER PRIMARY KEY,case_id TEXT NOT NULL)")
            c.execute("CREATE TABLE calls (case_id TEXT PRIMARY KEY,count INTEGER NOT NULL)")

        class Receiver(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                assert set(body) == {"case_id", "category", "resolved_at"}
                key = body["case_id"]
                assert key == self.headers["Idempotency-Key"]
                with closing(sqlite3.connect(remote)) as conn, conn:
                    conn.execute("BEGIN IMMEDIATE")
                    conn.execute("INSERT INTO calls VALUES(?,1) ON CONFLICT(case_id) DO UPDATE SET count=count+1", (key,))
                    count = conn.execute("SELECT count FROM calls WHERE case_id=?", (key,)).fetchone()[0]
                    before = key.startswith("before-") and count == 1
                    after = key.startswith("after-") and count == 1
                    if not before:
                        rid = conn.execute("INSERT INTO receipts(case_id) VALUES(?)", (key,)).lastrowid
                if before or after:
                    self.close_connection = True
                    self.connection.shutdown(socket.SHUT_RDWR)
                    self.connection.close()
                    return
                data = json.dumps({"external_id": f"receiver-{rid}"}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        def transport(payload):
            request = urllib.request.Request(
                f"http://127.0.0.1:{server.server_port}/crm", data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json", "Idempotency-Key": payload["case_id"]}, method="POST")
            with opener.open(request, timeout=5) as response:
                return json.loads(response.read(65536))["external_id"]

        def remote_rows():
            with closing(sqlite3.connect(remote)) as c:
                return c.execute("SELECT case_id,id FROM receipts").fetchall()

        def call_count():
            with closing(sqlite3.connect(remote)) as c:
                return c.execute("SELECT COALESCE(sum(count),0) FROM calls").fetchone()[0]

        start = time.perf_counter()
        try:
            keys = [f"{prefix}-{i:03}" for prefix, count in (
                ("normal", groups*3), ("before", groups), ("after", groups)) for i in range(count)]
            for key in keys:
                lc.intake(db, key, "Synthetic refund")
                lc.approve(db, key, "billing")
                lc.resolve(db, key, "Synthetic resolution")
            acknowledged = 0
            for key in keys:
                try:
                    crm_sync.sync(db, key, transport)
                    acknowledged += 1
                except crm_sync.SyncBlocked:
                    pass
            first_remote = len(remote_rows())
            uncertain = [r for r in crm_sync.records(db) if r["state"] == "review_required"]
            first_calls = call_count()
            blocked = 0
            for r in uncertain:
                try:
                    crm_sync.sync(db, r["id"], transport)
                except crm_sync.SyncBlocked:
                    blocked += 1
            no_blind_requests = call_count() == first_calls
            remote_ids = {key: f"receiver-{rid}" for key, rid in remote_rows()}
            received = absent = 0
            for r in uncertain:
                key = r["id"]
                external = remote_ids.get(key)
                crm_sync.reconcile(db, key, r["attempt"], r["attempt_status"],
                    "received" if external else "not_received", f"synthetic-ledger:{key}",
                    external_id=external, sender_stopped=True)
                if external:
                    received += 1
                else:
                    absent += 1
                    crm_sync.sync(db, key, transport)
            final = crm_sync.records(db)
            ledger = remote_rows()
            mapped = {key: f"receiver-{rid}" for key, rid in ledger}
            replay_calls = call_count()
            replayed = sum(crm_sync.sync(db, key, transport) == mapped[key] for key in keys)
            with closing(lc.connect(db)) as c:
                integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
            checks = {
                "first_acknowledgments": acknowledged == groups*3,
                "uncertain_count": len(uncertain) == groups*2,
                "receiver_committed_before_recovery": first_remote == groups*4,
                "all_blind_retries_blocked": blocked == groups*2 and no_blind_requests,
                "verified_received_and_absent": received == absent == groups,
                "all_synced_and_matching": len(final) == n and all(
                    r["state"] == "synced" and r["external_id"] == mapped[r["id"]] for r in final),
                "no_duplicate_receiver_records": len(ledger) == len(mapped) == n,
                "receipt_replays_no_http": replayed == n and call_count() == replay_calls == groups*6,
                "audit_and_integrity": len(crm_sync.reconciliations(db)) == groups*2
                    and len(crm_sync.attempts(db)) == groups*6 and integrity == "ok",
            }
            return {"scope": "synthetic localhost HTTP; non-idempotent SQLite receiver; deliberately closed connections",
                    "cases": n, "initial_acknowledged": acknowledged, "initial_receiver_records": first_remote,
                    "uncertain": len(uncertain), "blocked_blind_retries": blocked,
                    "verified_received": received, "verified_absent_then_retried": absent,
                    "final_local_synced": sum(r["state"] == "synced" for r in final),
                    "final_receiver_records": len(ledger), "duplicate_receiver_records": len(ledger)-len(mapped),
                    "http_requests": call_count(), "receipt_replays": replayed, "integrity": integrity,
                    "audited_reconciliations": len(crm_sync.reconciliations(db)),
                    "duration_seconds": round(time.perf_counter()-start, 3),
                    "checks": checks, "passed": all(checks.values())}
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--groups", type=int, default=20)
    args = parser.parse_args()
    result = run(args.groups)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
