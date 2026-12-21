"""Local end-to-end ticket lifecycle; notification delivery is external."""
import sqlite3
import logging
import json
import re
import os
import job_queue
import candidate_classifier as candidate
from contextlib import closing
from datetime import datetime, timezone
from triage import classify, CATEGORIES

def now():
    return datetime.now(timezone.utc).isoformat()

# Core schema is migrated once per database, not recreated on every request.
from storage import connect

class IdempotencyConflict(ValueError):
    """An existing intake key was submitted with a different payload."""


def shadow_paused():
    """Process-scoped operational pause; restart all senders with the same setting."""
    return os.environ.get("RELAY_SHADOW_PAUSED")=="1"

def intake(path,key,message,*,async_shadow=None,idempotency_key=None):
    if not key.strip() or len(key)>120 or len(message)>10000:
        raise ValueError("Invalid intake")
    if idempotency_key is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,119}",idempotency_key):
        raise ValueError("Invalid idempotency key")
    prediction,_=classify(message)
    if async_shadow is None:
        async_shadow=os.environ.get("RELAY_SHADOW_ASYNC")=="1"
    if shadow_paused():
        async_shadow=False
        metadata=(candidate.VERSION,None,None,"paused")
    elif not async_shadow:
        try:
            shadow=candidate.predict(message)
            metadata=(shadow["version"],shadow["category"],shadow["margin"],shadow["attention"])
        except Exception:
            # The experimental model must never break the incumbent intake path.
            logging.getLogger("fde.shadow").warning("Shadow prediction unavailable")
            metadata=(candidate.VERSION,None,None,"unavailable")
    with closing(connect(path)) as c,c:
        if idempotency_key is not None:
            # Serialize lookup and creation. A concurrent retry sees the committed
            # receipt, never a partially created case or duplicate shadow job.
            c.execute("BEGIN IMMEDIATE")
            receipt=c.execute("SELECT response_json FROM intake_receipts WHERE idempotency_key=?",
                              (idempotency_key,)).fetchone()
            if receipt is not None:
                original=json.loads(receipt["response_json"])
                if original["message"]!=message:
                    raise IdempotencyConflict("Idempotency key already used with a different message")
                return original
        c.execute("INSERT INTO cases(id,message,prediction,status,created) VALUES(?,?,?,'pending',?)",(key,message,prediction,now()))
        stamp=now()
        if async_shadow:
            job_queue.enqueue(c,key,candidate.VERSION)
        else:
            c.execute("INSERT INTO shadow_predictions VALUES(?,?,?,?,?,?)",(key,*metadata,stamp))
        c.execute("INSERT INTO case_events(case_id,action,recorded_at) VALUES(?,?,?)",(key,"intake",stamp))
        result=dict(c.execute("SELECT * FROM cases WHERE id=?",(key,)).fetchone())
        if idempotency_key is not None:
            c.execute("INSERT INTO intake_receipts VALUES(?,?,?,?)",
                      (idempotency_key,key,json.dumps(result,ensure_ascii=False),stamp))
    return result

def get(path,key):
    with closing(connect(path)) as c:
        row=c.execute("SELECT * FROM cases WHERE id=?",(key,)).fetchone()
        if row is None: raise ValueError("Unknown case")
        return dict(row)

def approve(path,key,category,owner=None,*,suggestion_id=None):
    if category not in CATEGORIES: raise ValueError("Invalid category")
    with closing(connect(path)) as c,c:
        c.execute("BEGIN IMMEDIATE")
        case=c.execute("SELECT prediction,status FROM cases WHERE id=?",(key,)).fetchone()
        if case is None or case["status"]!="pending":
            raise ValueError("Case not pending")
        if suggestion_id is not None and c.execute(
            "SELECT 1 FROM ai_suggestions WHERE suggestion_id=? AND case_id=?",
            (suggestion_id,key)).fetchone() is None:
            raise ValueError("Suggestion does not belong to this case")
        if c.execute("UPDATE cases SET category=?,status='routed' WHERE id=? AND status='pending'",(category,key)).rowcount!=1:
            raise ValueError("Case not pending")
        if owner is not None:
            if not owner.strip() or len(owner)>120: raise ValueError("Invalid owner")
            c.execute("INSERT INTO assignments VALUES(?,?,?)",(key,owner.strip(),now()))
        stamp=now()
        c.execute("INSERT INTO review_decisions VALUES(?,?,?,?,?)",(key,case["prediction"],suggestion_id,category,stamp))
        c.execute("INSERT INTO case_events(case_id,action,recorded_at) VALUES(?,?,?)",(key,"approved",stamp))
        result=dict(c.execute("SELECT * FROM cases WHERE id=?",(key,)).fetchone())
    return result

def resolve(path,key,resolution):
    if not resolution.strip() or len(resolution)>10000: raise ValueError("Invalid resolution")
    with closing(connect(path)) as c,c:
        stamp=now()
        if c.execute("UPDATE cases SET resolution=?,status='resolved',resolved=? WHERE id=? AND status='routed'",(resolution,stamp,key)).rowcount!=1:
            raise ValueError("Case not routed")
        c.execute("INSERT INTO notification_outbox VALUES(?,?,?)",(key,resolution,stamp))
        c.execute("INSERT INTO case_events(case_id,action,recorded_at) VALUES(?,?,?)",(key,"resolved",stamp))
        result=dict(c.execute("SELECT * FROM cases WHERE id=?",(key,)).fetchone())
    return result

def summary(path):
    with closing(connect(path)) as c,c:
        c.execute("BEGIN")
        counts={r[0]:r[1] for r in c.execute("SELECT status,count(*) FROM cases GROUP BY status")}
        return {"pending":counts.get("pending",0),"routed":counts.get("routed",0),"resolved":counts.get("resolved",0),"notifications_queued":c.execute("SELECT count(*) FROM notification_outbox").fetchone()[0]}


def shadow_predictions(path,key=None):
    """Return shadow evidence, optionally scoped to one case."""
    with closing(connect(path)) as c:
        sql="""SELECT s.*,cases.prediction AS incumbent_prediction,
            cases.category AS reviewed_category FROM shadow_predictions s
            JOIN cases ON s.case_id=cases.id"""
        if key is not None:
            return [dict(r) for r in c.execute(sql+" WHERE s.case_id=?",(key,))]
        return [dict(r) for r in c.execute(sql+" ORDER BY s.recorded_at DESC")]
