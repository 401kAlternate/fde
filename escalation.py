from contextlib import closing
from datetime import datetime, timezone
import lifecycle as lc

def scan(path,target_hours,at=None):
    if target_hours<=0: raise ValueError("Positive SLA required")
    at=at or datetime.now(timezone.utc)
    with closing(lc.connect(path)) as c,c:
        c.execute("CREATE TABLE IF NOT EXISTS escalations (case_id TEXT PRIMARY KEY, detected_at TEXT NOT NULL, target_hours INTEGER NOT NULL)")
        c.execute("BEGIN IMMEDIATE")
        count=0
        for row in c.execute("SELECT id,created FROM cases WHERE status!='resolved'").fetchall():
            if (at-datetime.fromisoformat(row["created"])).total_seconds()>target_hours*3600:
                count+=c.execute("INSERT OR IGNORE INTO escalations VALUES(?,?,?)",(row["id"],at.isoformat(),target_hours)).rowcount
        return count

def queue(path):
    with closing(lc.connect(path)) as c,c:
        c.execute("CREATE TABLE IF NOT EXISTS escalations (case_id TEXT PRIMARY KEY, detected_at TEXT NOT NULL, target_hours INTEGER NOT NULL)")
        return [dict(r) for r in c.execute("SELECT escalations.*,cases.status,assignments.owner FROM escalations JOIN cases ON cases.id=escalations.case_id LEFT JOIN assignments ON cases.id=assignments.case_id ORDER BY detected_at DESC")]
