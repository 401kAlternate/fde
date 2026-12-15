"""Operator-triggered delivery to a trusted, configured HTTPS webhook."""
import os,json,urllib.request,urllib.parse
from contextlib import closing
import lifecycle as lc

def connect(path):
    c=lc.connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS delivery_attempts (case_id TEXT NOT NULL, attempt INTEGER NOT NULL, status TEXT NOT NULL, recorded_at TEXT NOT NULL, PRIMARY KEY(case_id,attempt))")
    c.commit()
    return c

def receipts(path):
    with closing(connect(path)) as c:
        return [dict(r) for r in c.execute("SELECT * FROM delivery_attempts ORDER BY recorded_at DESC")]

def send(payload):
    url=os.environ.get("RELAY_WEBHOOK_URL","")
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Configure a trusted HTTPS webhook")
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
        if any(r[0] in ("accepted","in_progress") for r in history) or len(history)>=3:
            raise ValueError("Already accepted, in progress, or retry limit reached")
        attempt=len(history)+1
        c.execute("INSERT INTO delivery_attempts VALUES(?,?,?,?)",(key,attempt,"in_progress",lc.now()))
    try:
        transport({"case_id":key,"resolution":row["body"]})
        status="accepted"
    except Exception:
        status="failed"
    with closing(connect(path)) as c,c:
        c.execute("UPDATE delivery_attempts SET status=?,recorded_at=? WHERE case_id=? AND attempt=?",(status,lc.now(),key,attempt))
    return status
