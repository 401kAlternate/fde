"""Operator-triggered CRM upsert with durable, conservative recovery."""
import json
import os
import urllib.parse
import urllib.request
from contextlib import closing

import lifecycle as lc

MAX_ATTEMPTS = 3
UNCERTAIN = {"in_progress", "unknown"}


class NotSent(Exception):
    """Transport certifies that no request was attempted."""


class SyncBlocked(ValueError):
    """A safe operator-facing failure; do not infer receiver outcome."""


def connect(path):
    c = lc.connect(path)
    try:
        with c:
            c.execute("CREATE TABLE IF NOT EXISTS crm_sync (case_id TEXT PRIMARY KEY, external_id TEXT NOT NULL, synced_at TEXT NOT NULL)")
            c.execute("""CREATE TABLE IF NOT EXISTS crm_attempts (
                case_id TEXT NOT NULL, attempt INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('in_progress','unknown','not_sent','accepted')),
                recorded_at TEXT NOT NULL, PRIMARY KEY(case_id, attempt))""")
            c.execute("""CREATE TABLE IF NOT EXISTS crm_reconciliations (
                case_id TEXT NOT NULL, attempt INTEGER NOT NULL, prior_status TEXT NOT NULL,
                outcome TEXT NOT NULL, evidence TEXT NOT NULL, recorded_at TEXT NOT NULL,
                PRIMARY KEY(case_id,attempt))""")
        return c
    except BaseException:
        c.close()
        raise


def records(path):
    """Resolved case backlog, derived from receipts and latest attempts."""
    with closing(connect(path)) as c:
        rows = c.execute("""SELECT cases.id,cases.category,cases.resolved,
            crm_sync.external_id,crm_sync.synced_at,
            COALESCE(a.attempt,0) AS attempt,a.status AS attempt_status,
            a.recorded_at AS attempt_recorded_at
            FROM cases LEFT JOIN crm_sync ON cases.id=crm_sync.case_id
            LEFT JOIN crm_attempts a ON a.case_id=cases.id AND a.attempt=(
                SELECT MAX(b.attempt) FROM crm_attempts b WHERE b.case_id=cases.id)
            WHERE cases.status='resolved' ORDER BY cases.resolved,cases.id""")
        result = []
        for row in rows:
            r = dict(row)
            if r["external_id"] is not None:
                state = "synced"
            elif r["attempt_status"] in UNCERTAIN or r["attempt_status"] == "accepted":
                state = "review_required"
            elif r["attempt"] >= MAX_ATTEMPTS:
                state = "retry_exhausted"
            else:
                state = "ready"
            r.update(state=state, retry_eligible=state == "ready")
            result.append(r)
        return result


def attempts(path):
    with closing(connect(path)) as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM crm_attempts ORDER BY recorded_at DESC,case_id,attempt")]


def reconciliations(path):
    with closing(connect(path)) as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM crm_reconciliations ORDER BY recorded_at DESC,case_id,attempt")]


def send(payload):
    url = os.environ.get("RELAY_CRM_URL", "")
    try:
        u = urllib.parse.urlsplit(url)
        valid = u.scheme == "https" and u.hostname and not u.username and not u.password
    except ValueError:
        valid = False
    if not valid:
        raise NotSent("Trusted HTTPS CRM endpoint required")

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    headers = {"Content-Type": "application/json", "Idempotency-Key": payload["case_id"]}
    token = os.environ.get("RELAY_CRM_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=5) as r:
        if not 200 <= r.status < 300:
            raise RuntimeError("CRM rejected request")
        raw = r.read(65537)
        if len(raw) > 65536:
            raise ValueError("Oversized CRM response")
        return json.loads(raw)["external_id"]


def _valid_reference(value):
    return (isinstance(value, str) and 0 < len(value) <= 256
            and value == value.strip() and value.isprintable())


def _receipt_available(c, key, external):
    return _valid_reference(external) and c.execute(
        "SELECT 1 FROM crm_sync WHERE external_id=? AND case_id<>?", (external, key)
    ).fetchone() is None


def sync(path, key, transport=send):
    """Return a stored external ID or make one bounded, guarded attempt."""
    case = lc.get(path, key)
    if case["status"] != "resolved":
        raise ValueError("Only resolved cases can sync")
    with closing(connect(path)) as c, c:
        c.execute("BEGIN IMMEDIATE")
        existing = c.execute("SELECT external_id FROM crm_sync WHERE case_id=?", (key,)).fetchone()
        if existing:
            return existing[0]
        last = c.execute("SELECT attempt,status FROM crm_attempts WHERE case_id=? ORDER BY attempt DESC LIMIT 1", (key,)).fetchone()
        if last and last["status"] != "not_sent":
            raise SyncBlocked("CRM outcome uncertain: verify the receiver before retrying")
        attempt = 1 if last is None else last["attempt"] + 1
        if attempt > MAX_ATTEMPTS:
            raise SyncBlocked("CRM retry limit reached; escalate to integration owner")
        c.execute("INSERT INTO crm_attempts VALUES(?,?,?,?)", (key, attempt, "in_progress", lc.now()))

    external = None
    try:
        external = transport({"case_id": key, "category": case["category"], "resolved_at": case["resolved"]})
        status = "accepted" if _valid_reference(external) else "unknown"
    except NotSent:
        status = "not_sent"
    except Exception:
        # HTTP errors, malformed replies, timeouts and disconnects never prove absence.
        status = "unknown"

    # A process death or transaction failure leaves in_progress, requiring verification.
    with closing(connect(path)) as c, c:
        c.execute("BEGIN IMMEDIATE")
        current = c.execute("SELECT status FROM crm_attempts WHERE case_id=? AND attempt=?", (key, attempt)).fetchone()
        if current is None or current["status"] != "in_progress":
            raise SyncBlocked("CRM attempt changed; refresh receipt history")
        if status == "accepted" and not _receipt_available(c, key, external):
            status = "unknown"
        stamp = lc.now()
        if status == "accepted":
            c.execute("INSERT INTO crm_sync VALUES(?,?,?)", (key, external, stamp))
        c.execute("UPDATE crm_attempts SET status=?,recorded_at=? WHERE case_id=? AND attempt=?",
                  (status, stamp, key, attempt))
    if status == "accepted":
        return external
    if status == "not_sent":
        raise SyncBlocked("CRM request definitely not sent; bounded retry is available")
    raise SyncBlocked("CRM outcome uncertain: verify the receiver before retrying")


def reconcile(path, key, attempt, expected_status, outcome, evidence, *,
              external_id=None, sender_stopped=False):
    """Commit verified receiver evidence; no network traffic is initiated."""
    if not sender_stopped:
        raise ValueError("Confirm the previous sender is stopped and receiver was checked")
    if not _valid_reference(evidence):
        raise ValueError("Enter a non-sensitive receiver verification reference (1–256 characters)")
    if expected_status not in UNCERTAIN or outcome not in ("received", "not_received"):
        raise ValueError("Specify an uncertain attempt and verified outcome")
    if outcome == "received" and not _valid_reference(external_id):
        raise ValueError("Verified external CRM ID is required")
    if outcome == "not_received" and external_id is not None:
        raise ValueError("Do not supply an external ID for verified absence")
    with closing(connect(path)) as c, c:
        c.execute("BEGIN IMMEDIATE")
        last = c.execute("SELECT attempt,status FROM crm_attempts WHERE case_id=? ORDER BY attempt DESC LIMIT 1", (key,)).fetchone()
        if last is None or last["attempt"] != attempt or last["status"] != expected_status:
            raise SyncBlocked("CRM attempt changed; refresh receipt history")
        if c.execute("SELECT 1 FROM crm_sync WHERE case_id=?", (key,)).fetchone():
            raise SyncBlocked("CRM receipt already exists")
        stamp = lc.now()
        status = "accepted" if outcome == "received" else "not_sent"
        if outcome == "received":
            if not _receipt_available(c, key, external_id):
                raise ValueError("External CRM ID is already associated with another case")
            c.execute("INSERT INTO crm_sync VALUES(?,?,?)", (key, external_id, stamp))
        c.execute("UPDATE crm_attempts SET status=?,recorded_at=? WHERE case_id=? AND attempt=?",
                  (status, stamp, key, attempt))
        c.execute("INSERT INTO crm_reconciliations VALUES(?,?,?,?,?,?)",
                  (key, attempt, expected_status, outcome, evidence, stamp))
    return status
