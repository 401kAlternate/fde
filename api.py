import os, secrets
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from triage import tickets, metrics, review, classify
app=FastAPI(title="FDE Support Operations API",version="0.3.0")
bearer=HTTPBearer(auto_error=False)
def authorize(credentials: HTTPAuthorizationCredentials=Depends(bearer)):
    token=os.environ.get("FDE_API_TOKEN")
    if not token: raise HTTPException(503,"API token not configured")
    if not credentials or not secrets.compare_digest(credentials.credentials.encode(),token.encode()):
        raise HTTPException(401,"Unauthorized")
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
