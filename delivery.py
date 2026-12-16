"""Operator-triggered delivery and conservative reconciliation of uncertain sends."""
import os,json,urllib.request,urllib.parse
from contextlib import closing
import lifecycle as lc

MAX_ATTEMPTS=3
UNCERTAIN={"in_progress","unknown","failed"}  # failed is ambiguous in legacy DBs

class NotSent(Exception):
    """Only raise when it is certain the network request was never attempted."""

def connect(path):
    c=lc.connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS delivery_attempts (case_id TEXT NOT NULL, attempt INTEGER NOT NULL, status TEXT NOT NULL, recorded_at TEXT NOT NULL, PRIMARY KEY(case_id,attempt))")
    c.execute("""CREATE TABLE IF NOT EXISTS delivery_reconciliations (
        case_id TEXT NOT NULL, attempt INTEGER NOT NULL, prior_status TEXT NOT NULL,
        outcome TEXT NOT NULL, evidence TEXT NOT NULL, recorded_at TEXT NOT NULL,
        PRIMARY KEY(case_id,attempt))""")
    c.commit()
    return c

def receipts(path):
    with closing(connect(path)) as c:
        return [dict(r) for r in c.execute("SELECT * FROM delivery_attempts ORDER BY recorded_at DESC")]

def reconciliation_history(path):
    with closing(connect(path)) as c:
        return [dict(r) for r in c.execute("SELECT * FROM delivery_reconciliations ORDER BY recorded_at DESC")]

def unresolved(path):
    with closing(connect(path)) as c:
        latest=c.execute("""SELECT d.* FROM delivery_attempts d WHERE d.attempt=(
            SELECT MAX(a.attempt) FROM delivery_attempts a WHERE a.case_id=d.case_id)
            ORDER BY d.recorded_at DESC""")
        return [dict(r) for r in latest if r["status"] in UNCERTAIN]

def send(payload):
    url=os.environ.get("RELAY_WEBHOOK_URL","")
    try:
        parsed=urllib.parse.urlsplit(url)
        valid=parsed.scheme=="https" and parsed.hostname and not parsed.username and not parsed.password
    except ValueError:
        valid=False
    if not valid:
        raise NotSent("Configure a trusted HTTPS webhook")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    request=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","Idempotency-Key":payload["case_id"]},method="POST")
    with urllib.request.build_opener(NoRedirect()).open(request,timeout=5) as response:
        if not 200<=response.status<300: raise RuntimeError("Delivery rejected")

def deliver(path,key,transport=send):
    with closing(connect(path)) as c,c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT * FROM notification_outbox WHERE case_id=?",(key,)).fetchone()
        if row is None: raise ValueError("Unknown notification")
        history=c.execute("SELECT status FROM delivery_attempts WHERE case_id=? ORDER BY attempt",(key,)).fetchall()
        if any(r[0]=="accepted" for r in history):
            raise ValueError("Already accepted")
        if history and history[-1][0] in UNCERTAIN:
            raise ValueError("Uncertain delivery: reconcile with the receiver before retrying")
        if len(history)>=MAX_ATTEMPTS:
            raise ValueError("Retry limit reached")
        attempt=len(history)+1
        c.execute("INSERT INTO delivery_attempts VALUES(?,?,?,?)",(key,attempt,"in_progress",lc.now()))
    try:
        transport({"case_id":key,"resolution":row["body"]})
        status="accepted"
    except NotSent:
        status="not_sent"
    except Exception:
        # Timeouts, HTTP errors and disconnects do not prove non-delivery.
        status="unknown"
    with closing(connect(path)) as c,c:
        if c.execute("""UPDATE delivery_attempts SET status=?,recorded_at=?
            WHERE case_id=? AND attempt=? AND status='in_progress'""",
            (status,lc.now(),key,attempt)).rowcount!=1:
            raise ValueError("Attempt already reconciled; inspect receipts")
    return status

def reconcile(path,key,attempt,expected_status,outcome,evidence,*,sender_stopped=False):
    """Record a verified receiver outcome; never initiate network traffic.

    Operator must first ensure that the previous sender is quiescent, check the
    receiver's authoritative record and supply a non-sensitive reference.
    """
    if not sender_stopped:
        raise ValueError("Confirm the previous sender is stopped and receiver was checked")
    if outcome not in ("received","not_received"):
        raise ValueError("Specify a verified receiver outcome")
    if not isinstance(evidence,str) or not evidence.strip() or len(evidence)>256:
        raise ValueError("A non-sensitive verification reference (1–256 characters) is required")
    if expected_status not in UNCERTAIN:
        raise ValueError("Attempt is not eligible for reconciliation")
    status="accepted" if outcome=="received" else "not_sent"
    with closing(connect(path)) as c,c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT attempt,status FROM delivery_attempts WHERE case_id=? ORDER BY attempt DESC LIMIT 1",(key,)).fetchone()
        if row is None or row["attempt"]!=attempt or row["status"]!=expected_status:
            raise ValueError("Attempt changed; refresh receipts before reconciliation")
        stamp=lc.now()
        c.execute("UPDATE delivery_attempts SET status=?,recorded_at=? WHERE case_id=? AND attempt=?",
                  (status,stamp,key,attempt))
        c.execute("INSERT INTO delivery_reconciliations VALUES(?,?,?,?,?,?)",
                  (key,attempt,expected_status,outcome,evidence.strip(),stamp))
    return status
