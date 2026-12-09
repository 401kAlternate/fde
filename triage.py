import csv, re, sqlite3
from contextlib import closing
from datetime import datetime, timezone
CATEGORIES = ("billing","technical","general")
def classify(message):
    if not isinstance(message,str) or not message.strip(): raise ValueError("Empty message")
    for category,pattern in [("billing",r"\b(refund|cancel|charged|billing|invoice|payment|subscription)\b"),("technical",r"\b(error|broken|login|password|crash|bug|failed|cannot access)\b")]:
        match=re.search(pattern,message,re.I)
        if match: return category,"matched:"+match.group().lower()
    return "general","default:no_rules_matched"
def connect(db):
    c=sqlite3.connect(db)
    c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY,message TEXT NOT NULL,prediction TEXT NOT NULL,reason TEXT NOT NULL,review TEXT,reviewed_at TEXT)")
    return c
def ingest(path,db):
    rows=[]; seen=set()
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not {"id","message"}.issubset(reader.fieldnames or []): raise ValueError("Expected id,message")
        for r in reader:
            k=(r["id"] or "").strip(); m=(r["message"] or "").strip()
            if not k or k in seen or len(k)>120 or len(m)>10000: raise ValueError("Invalid or duplicate ID")
            seen.add(k); rows.append((k,m,*classify(m)))
    with closing(connect(db)) as c, c:
        before=c.total_changes
        c.executemany("INSERT OR IGNORE INTO tickets(id,message,prediction,reason) VALUES(?,?,?,?)",rows)
        n=c.total_changes-before
    return {"processed":len(rows),"inserted":n,"duplicates":len(rows)-n}
def tickets(db):
    with closing(connect(db)) as c:
        return [dict(r) for r in c.execute("SELECT * FROM tickets ORDER BY id")]
def review(db,id,category):
    if category not in CATEGORIES: raise ValueError("Invalid category")
    with closing(connect(db)) as c,c:
        if c.execute("UPDATE tickets SET review=?,reviewed_at=? WHERE id=? AND review IS NULL",(category,datetime.now(timezone.utc).isoformat(),id)).rowcount!=1: raise ValueError("Missing or already reviewed")
def metrics(db):
    rows=tickets(db); reviewed=[r for r in rows if r["review"] is not None]
    correct=sum(r["review"]==r["prediction"] for r in reviewed)
    return {"tickets":len(rows),"pending":len(rows)-len(reviewed),"reviewed":len(reviewed),"accuracy":correct/len(reviewed) if reviewed else None}
def evaluate(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    if not rows or any(r.get("expected_category") not in CATEGORIES for r in rows): raise ValueError("Invalid evaluation dataset")
    errors=[r["id"] for r in rows if classify(r["message"])[0]!=r["expected_category"]]
    return {"samples":len(rows),"correct":len(rows)-len(errors),"accuracy":1-len(errors)/len(rows),"errors":errors}
