import csv, re, sqlite3
from contextlib import closing
from datetime import datetime, timezone
CATEGORIES=("billing","technical","general")
def classify(message):
    if not isinstance(message,str) or not message.strip(): raise ValueError("Empty message")
    for category,pattern in [("billing",r"\b(refund|charged|charge|invoice|payment|subscription|billing)\b"),("technical",r"\b(error|login|password|crash(?:es)?|bug|failed)\b")]:
        match=re.search(pattern,message,re.I)
        if match: return category,match.group(0).lower()
    return "general","no rule matched"
def connect(db):
    c=sqlite3.connect(db)
    c.row_factory=sqlite3.Row
    c.executescript("""CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY,message TEXT NOT NULL,prediction TEXT NOT NULL,reason TEXT NOT NULL,review TEXT);
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ticket_id TEXT,category TEXT,reviewed_at TEXT);""")
    return c
def ingest(db,path):
    rows=[]; seen=set()
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not {"id","message"}.issubset(reader.fieldnames or []): raise ValueError("Expected id,message")
        for row in reader:
            key=(row["id"] or "").strip(); msg=(row["message"] or "").strip()
            if not key or key in seen or len(key)>120 or len(msg)>10000: raise ValueError("Invalid or duplicate ID or oversized message")
            seen.add(key); rows.append((key,msg,*classify(msg)))
    with closing(connect(db)) as c, c:
        before=c.total_changes
        c.executemany("INSERT OR IGNORE INTO tickets(id,message,prediction,reason) VALUES(?,?,?,?)",rows)
        return {"processed":len(rows),"inserted":c.total_changes-before}
def tickets(db):
    with closing(connect(db)) as c: return [dict(r) for r in c.execute("SELECT * FROM tickets ORDER BY id")]
def review(db,key,category):
    if category not in CATEGORIES: raise ValueError("Invalid category")
    with closing(connect(db)) as c,c:
        if c.execute("UPDATE tickets SET review=? WHERE id=? AND review IS NULL",(category,key)).rowcount!=1: raise ValueError("Unknown or already reviewed ticket")
        c.execute("INSERT INTO audit(ticket_id,category,reviewed_at) VALUES(?,?,?)",(key,category,datetime.now(timezone.utc).isoformat()))
def metrics(db):
    rows=tickets(db); reviewed=[r for r in rows if r["review"] is not None]
    return {"total":len(rows),"pending":len(rows)-len(reviewed),"reviewed":len(reviewed),"accuracy":sum(r["review"]==r["prediction"] for r in reviewed)/len(reviewed) if reviewed else None}
def evaluate(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    if not rows or any(r.get("expected_category") not in CATEGORIES for r in rows): raise ValueError("Invalid evaluation set")
    errors=[r["id"] for r in rows if classify(r["message"])[0]!=r["expected_category"]]
    return {"samples":len(rows),"correct":len(rows)-len(errors),"accuracy":1-len(errors)/len(rows),"errors":errors}
