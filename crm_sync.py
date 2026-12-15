"""Synthetic pilot CRM integration via a trusted HTTPS upsert endpoint."""
import os,json,urllib.request,urllib.parse
from contextlib import closing
import lifecycle as lc

def connect(path):
    c=lc.connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS crm_sync (case_id TEXT PRIMARY KEY, external_id TEXT NOT NULL, synced_at TEXT NOT NULL)")
    c.commit()
    return c

def records(path):
    with closing(connect(path)) as c:
        return [dict(r) for r in c.execute("SELECT cases.id,cases.category,cases.resolved,crm_sync.external_id,crm_sync.synced_at FROM cases LEFT JOIN crm_sync ON cases.id=crm_sync.case_id WHERE cases.status='resolved'")]

def send(payload):
    url=os.environ.get("RELAY_CRM_URL","")
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password: raise ValueError("Trusted HTTPS CRM endpoint required")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    headers={"Content-Type":"application/json","Idempotency-Key":payload["case_id"]}
    token=os.environ.get("RELAY_CRM_TOKEN")
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers=headers,method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=5) as r:
        return json.loads(r.read(65536))["external_id"]

def sync(path,key,transport=send):
    case=lc.get(path,key)
    if case["status"]!="resolved": raise ValueError("Only resolved cases can sync")
    with closing(connect(path)) as c:
        existing=c.execute("SELECT external_id FROM crm_sync WHERE case_id=?",(key,)).fetchone()
        if existing: return existing[0]
    external=transport({"case_id":key,"category":case["category"],"resolved_at":case["resolved"]})
    if not isinstance(external,str) or not external.strip() or len(external)>256: raise ValueError("Invalid CRM receipt")
    with closing(connect(path)) as c,c:
        c.execute("INSERT OR IGNORE INTO crm_sync VALUES(?,?,?)",(key,external,lc.now()))
        return c.execute("SELECT external_id FROM crm_sync WHERE case_id=?",(key,)).fetchone()[0]
