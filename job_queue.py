"""Durable, fenced queue for local shadow inference only; no external side effects."""
import math
import secrets
import time
from contextlib import closing
from datetime import datetime,timezone
from storage import connect
from triage import CATEGORIES

MAX_ATTEMPTS=3
STATES=("queued","running","succeeded","dead")
PUBLIC_COLUMNS="""case_id,model_version,status,attempts,available_at,lease_until,
                  last_error,created_at,updated_at"""

def enqueue(c,key,model_version,now=None):
    """Called inside the intake transaction; no independent commit."""
    t=time.time() if now is None else now
    c.execute("""INSERT INTO shadow_jobs
        (case_id,model_version,status,attempts,available_at,created_at,updated_at)
        VALUES(?,?,'queued',0,?,?,?)""",(key,model_version,t,t,t))

def claim(path,now=None,lease_seconds=30):
    if not 1<=lease_seconds<=300:
        raise ValueError("Lease must be 1 to 300 seconds")
    with closing(connect(path)) as c,c:
        c.execute("BEGIN IMMEDIATE")
        t=time.time() if now is None else now
        # Expired final attempts must terminate rather than retry indefinitely.
        c.execute("""UPDATE shadow_jobs SET status='dead',last_error='lease_expired',
            lease_token=NULL,lease_until=NULL,updated_at=? WHERE status='running'
            AND lease_until<=? AND attempts>=?""",(t,t,MAX_ATTEMPTS))
        row=c.execute("""SELECT j.case_id,j.model_version,j.attempts,cases.message
            FROM shadow_jobs j JOIN cases ON cases.id=j.case_id
            WHERE j.attempts<? AND ((j.status='queued' AND j.available_at<=?)
            OR (j.status='running' AND j.lease_until<=?))
            ORDER BY j.available_at,j.created_at,j.case_id LIMIT 1""",(MAX_ATTEMPTS,t,t)).fetchone()
        if row is None:
            return None
        token=secrets.token_hex(16)
        c.execute("""UPDATE shadow_jobs SET status='running',attempts=attempts+1,
            lease_token=?,lease_until=?,updated_at=? WHERE case_id=?""",
            (token,t+lease_seconds,t,row["case_id"]))
        return {**dict(row),"attempts":row["attempts"]+1,"lease_token":token,"lease_until":t+lease_seconds}

def _valid_result(job,result):
    if result["version"]!=job["model_version"] or result["category"] not in CATEGORIES:
        raise ValueError("Invalid candidate result")
    margin=result["margin"]
    if not isinstance(margin,(int,float)) or not math.isfinite(margin) or not 0<=margin<=1:
        raise ValueError("Invalid candidate margin")
    if result["attention"] not in ("standard_review","low_evidence","close_margin"):
        raise ValueError("Invalid candidate attention")

def complete(path,job,result,now=None):
    _valid_result(job,result)
    with closing(connect(path)) as c,c:
        c.execute("BEGIN IMMEDIATE")
        t=time.time() if now is None else now
        changed=c.execute("""UPDATE shadow_jobs SET status='succeeded',lease_token=NULL,
            lease_until=NULL,last_error=NULL,updated_at=? WHERE case_id=? AND status='running'
            AND lease_token=? AND lease_until>? AND model_version=?""",
            (t,job["case_id"],job["lease_token"],t,job["model_version"])).rowcount
        if changed!=1:
            return False
        # Status and prediction commit together; stale lease holders cannot publish.
        c.execute("INSERT INTO shadow_predictions VALUES(?,?,?,?,?,?)",
            (job["case_id"],result["version"],result["category"],result["margin"],result["attention"],
             datetime.fromtimestamp(t,timezone.utc).isoformat()))
        return True

def fail(path,job,now=None,code="inference_failed"):
    if code not in ("inference_failed","model_version_mismatch"):
        raise ValueError("Unknown error code")
    with closing(connect(path)) as c,c:
        c.execute("BEGIN IMMEDIATE")
        t=time.time() if now is None else now
        row=c.execute("""SELECT attempts FROM shadow_jobs WHERE case_id=? AND status='running'
            AND lease_token=? AND lease_until>?""",(job["case_id"],job["lease_token"],t)).fetchone()
        if row is None:
            return "stale"
        status="dead" if row["attempts"]>=MAX_ATTEMPTS else "queued"
        # Retry after 1s then 2s; never exceed the bounded attempt count.
        delay=2**(row["attempts"]-1)
        c.execute("""UPDATE shadow_jobs SET status=?,available_at=?,lease_token=NULL,
            lease_until=NULL,last_error=?,updated_at=? WHERE case_id=?""",
            (status,t+delay,code,t,job["case_id"]))
        return "dead" if status=="dead" else "retry"

def records(path,key=None,limit=200):
    if not 1<=limit<=1000:
        raise ValueError("Invalid limit")
    with closing(connect(path)) as c:
        sql="SELECT "+PUBLIC_COLUMNS+" FROM shadow_jobs"
        if key is not None:
            rows=c.execute(sql+" WHERE case_id=?",(key,))
        else:
            rows=c.execute(sql+" ORDER BY updated_at DESC LIMIT ?",(limit,))
        return [dict(r) for r in rows]

def summary(path):
    with closing(connect(path)) as c:
        counts={r[0]:r[1] for r in c.execute("SELECT status,count(*) FROM shadow_jobs GROUP BY status")}
        return {s:counts.get(s,0) for s in STATES}
