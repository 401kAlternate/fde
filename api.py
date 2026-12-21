import os, secrets
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from triage import tickets, metrics, review, classify
app=FastAPI(title="FDE Support Operations API",version="0.4.0")
bearer=HTTPBearer(auto_error=False)
def require_scope(scope):
    def check(credentials: HTTPAuthorizationCredentials=Depends(bearer)):
        configured={"admin":os.environ.get("FDE_API_TOKEN"),"intake":os.environ.get("FDE_INTAKE_TOKEN"),"operator":os.environ.get("FDE_OPERATOR_TOKEN"),"report":os.environ.get("FDE_REPORT_TOKEN")}
        if not any(configured.values()): raise HTTPException(503,"API tokens not configured")
        if not credentials: raise HTTPException(401,"Unauthorized")
        matches=[role for role,token in configured.items() if token and secrets.compare_digest(credentials.credentials.encode(),token.encode())]
        if not matches: raise HTTPException(401,"Unauthorized")
        if len(matches)!=1: raise HTTPException(503,"API token configuration conflict")
        if matches[0] not in ("admin",scope): raise HTTPException(403,"Insufficient permission")
    return check

authorize=require_scope("admin")
intake_access=require_scope("intake")
operator_access=require_scope("operator")
report_access=require_scope("report")
def db(): return os.environ.get("FDE_DB","tickets.sqlite")
class Ticket(BaseModel):
    message: str=Field(min_length=1,max_length=10000)
class Review(BaseModel):
    category: Literal["billing","technical","general"]
@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/v1/classify",dependencies=[Depends(authorize)])
def classify_ticket(ticket: Ticket):
    try: category,reason=classify(ticket.message)
    except ValueError as exc: raise HTTPException(422,str(exc))
    return {"category":category,"reason":reason,"requires_review":True}
@app.get("/v1/tickets",dependencies=[Depends(authorize)])
def queue(): return tickets(db())
@app.get("/v1/metrics",dependencies=[Depends(authorize)])
def stats(): return metrics(db())
@app.post("/v1/tickets/{ticket_id}/review",dependencies=[Depends(authorize)])
def submit_review(ticket_id: str,body: Review):
    try: review(db(),ticket_id,body.category)
    except ValueError as exc: raise HTTPException(409,str(exc))
    return {"id":ticket_id,"category":body.category}

# V2 uses the same lifecycle and database as the browser workspace.
import lifecycle as lc
import job_queue
import uuid, sqlite3
from contextlib import closing

class Assignment(Review):
    owner: str=Field(min_length=1,max_length=120)

class Resolution(BaseModel):
    resolution: str=Field(min_length=1,max_length=10000)

@app.post("/v2/cases",status_code=201,dependencies=[Depends(intake_access)])
def create_case(body: Ticket, idempotency_key: str | None=Header(
        default=None,pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,119}$",
        description="Reuse the same key and message for retries; returns the original 201 response.")):
    try: return lc.intake(db(),uuid.uuid4().hex,body.message,idempotency_key=idempotency_key)
    except lc.IdempotencyConflict as exc: raise HTTPException(409,str(exc))
    except ValueError as exc: raise HTTPException(422,str(exc))

@app.get("/v2/cases",dependencies=[Depends(operator_access)])
def list_cases():
    with closing(lc.connect(db())) as c:
        return [dict(r) for r in c.execute("SELECT cases.*,assignments.owner FROM cases LEFT JOIN assignments ON cases.id=assignments.case_id ORDER BY created DESC")]

@app.get("/v2/cases/{key}",dependencies=[Depends(operator_access)])
def read_case(key: str):
    try: return lc.get(db(),key)
    except ValueError as exc: raise HTTPException(404,str(exc))

@app.get("/v2/cases/{key}/shadow",dependencies=[Depends(operator_access)])
def read_shadow(key: str):
    rows=lc.shadow_predictions(db(),key)
    if not rows:
        raise HTTPException(404,"No shadow prediction")
    return rows[0]

@app.get("/v2/cases/{key}/shadow-job",dependencies=[Depends(operator_access)])
def shadow_job(key: str):
    rows=job_queue.records(db(),key)
    if not rows:
        raise HTTPException(404,"No asynchronous shadow job")
    return rows[0]

@app.get("/v2/jobs/shadow",dependencies=[Depends(report_access)])
def shadow_job_summary():
    return job_queue.summary(db())

@app.post("/v2/cases/{key}/approve",dependencies=[Depends(operator_access)])
def approve_case(key: str,body: Assignment):
    try: return lc.approve(db(),key,body.category,body.owner)
    except ValueError as exc: raise HTTPException(409,str(exc))

@app.post("/v2/cases/{key}/resolve",dependencies=[Depends(operator_access)])
def resolve_case(key: str,body: Resolution):
    try: return lc.resolve(db(),key,body.resolution)
    except ValueError as exc: raise HTTPException(409,str(exc))

@app.get("/v2/metrics",dependencies=[Depends(report_access)])
def lifecycle_metrics(): return lc.summary(db())
