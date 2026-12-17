"""Local end-to-end ticket lifecycle; notification delivery is external."""
import sqlite3
import logging
import candidate_classifier as candidate
from contextlib import closing
from datetime import datetime, timezone
from triage import classify, CATEGORIES

def now():
    return datetime.now(timezone.utc).isoformat()

def connect(path):
    c=sqlite3.connect(path,timeout=10)
    c.row_factory=sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY, message TEXT NOT NULL,
    prediction TEXT NOT NULL, category TEXT, status TEXT NOT NULL,
    resolution TEXT, created TEXT NOT NULL, resolved TEXT);
    CREATE TABLE IF NOT EXISTS notification_outbox(case_id TEXT PRIMARY KEY,
    body TEXT NOT NULL, created TEXT NOT NULL);
    """)
    c.execute("CREATE TABLE IF NOT EXISTS assignments (case_id TEXT PRIMARY KEY, owner TEXT NOT NULL, assigned_at TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS case_events (event_id INTEGER PRIMARY KEY, case_id TEXT NOT NULL, action TEXT NOT NULL, recorded_at TEXT NOT NULL)")
    c.execute("""CREATE TABLE IF NOT EXISTS ai_suggestions (
        suggestion_id INTEGER PRIMARY KEY, case_id TEXT NOT NULL,
        category TEXT NOT NULL, source TEXT NOT NULL,
        configured_model TEXT NOT NULL, attempts INTEGER NOT NULL,
        latency_ms REAL NOT NULL, recorded_at TEXT NOT NULL)""")
    c.execute("""CREATE INDEX IF NOT EXISTS ai_suggestions_case ON ai_suggestions(case_id,suggestion_id)""")
    c.execute("""CREATE TABLE IF NOT EXISTS review_decisions (
        case_id TEXT PRIMARY KEY, rule_prediction TEXT NOT NULL,
        suggestion_id INTEGER, reviewed_category TEXT NOT NULL, recorded_at TEXT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS shadow_predictions (
        case_id TEXT PRIMARY KEY, model_version TEXT NOT NULL, category TEXT,
        margin REAL, attention TEXT NOT NULL, recorded_at TEXT NOT NULL)""")
    c.commit()
    return c

def intake(path,key,message):
    if not key.strip() or len(key)>120 or len(message)>10000:
        raise ValueError("Invalid intake")
    prediction,_=classify(message)
    try:
        shadow=candidate.predict(message)
        metadata=(shadow["version"],shadow["category"],shadow["margin"],shadow["attention"])
    except Exception:
        # The experimental model must never break the incumbent intake path.
        logging.getLogger("fde.shadow").warning("Shadow prediction unavailable")
        metadata=(candidate.VERSION,None,None,"unavailable")
    with closing(connect(path)) as c,c:
        c.execute("INSERT INTO cases(id,message,prediction,status,created) VALUES(?,?,?,'pending',?)",(key,message,prediction,now()))
        stamp=now()
        c.execute("INSERT INTO shadow_predictions VALUES(?,?,?,?,?,?)",(key,*metadata,stamp))
        c.execute("INSERT INTO case_events(case_id,action,recorded_at) VALUES(?,?,?)",(key,"intake",stamp))
    return get(path,key)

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
    return get(path,key)

def resolve(path,key,resolution):
    if not resolution.strip() or len(resolution)>10000: raise ValueError("Invalid resolution")
    with closing(connect(path)) as c,c:
        stamp=now()
        if c.execute("UPDATE cases SET resolution=?,status='resolved',resolved=? WHERE id=? AND status='routed'",(resolution,stamp,key)).rowcount!=1:
            raise ValueError("Case not routed")
        c.execute("INSERT INTO notification_outbox VALUES(?,?,?)",(key,resolution,stamp))
        c.execute("INSERT INTO case_events(case_id,action,recorded_at) VALUES(?,?,?)",(key,"resolved",stamp))
    return get(path,key)

def summary(path):
    with closing(connect(path)) as c:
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
