"""Persist minimal metadata about completed AI suggestions and review decisions."""
import os
import re
import time
from contextlib import closing
import lifecycle as lc
from triage import CATEGORIES
import reliability

def generate(path,key,*,consent=False,provider=None,sleep=time.sleep):
    """Invoke the configured provider only with explicit consent, for a pending case.

    provider and sleep are injectable for offline tests. No ticket text, provider
    response, API secret or exception content is copied into the provenance table.
    """
    if consent is not True:
        raise ValueError("Explicit consent required")
    case=lc.get(path,key)
    if case["status"]!="pending":
        raise ValueError("Case not pending")
    model=os.environ.get("OPENAI_MODEL","")
    if not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,120}",model):
        raise ValueError("Configure a valid model identifier")
    start=time.monotonic()
    if provider is None:
        result=reliability.suggest(case["message"])
    else:
        result=reliability.suggest(case["message"],provider=provider,sleep=sleep)
    elapsed=round((time.monotonic()-start)*1000,3)
    if result["category"] not in CATEGORIES or result["source"] not in ("ai","rules") or result["attempts"] not in (1,2):
        raise ValueError("Invalid suggestion metadata")
    with closing(lc.connect(path)) as c,c:
        # Record completed work even if another reviewer approved while it ran.
        cursor=c.execute("""INSERT INTO ai_suggestions
            (case_id,category,source,configured_model,attempts,latency_ms,recorded_at)
            VALUES(?,?,?,?,?,?,?)""",
            (key,result["category"],result["source"],model,result["attempts"],elapsed,lc.now()))
        return dict(c.execute("SELECT * FROM ai_suggestions WHERE suggestion_id=?",(cursor.lastrowid,)).fetchone())

def suggestions(path,key=None):
    with closing(lc.connect(path)) as c:
        if key is None:
            rows=c.execute("SELECT * FROM ai_suggestions ORDER BY suggestion_id DESC")
        else:
            rows=c.execute("SELECT * FROM ai_suggestions WHERE case_id=? ORDER BY suggestion_id DESC",(key,))
        return [dict(r) for r in rows]

def decisions(path):
    with closing(lc.connect(path)) as c:
        return [dict(r) for r in c.execute("""SELECT d.*,s.category AS suggested_category,
            s.source AS suggestion_source,s.configured_model FROM review_decisions d
            LEFT JOIN ai_suggestions s ON d.suggestion_id=s.suggestion_id
            ORDER BY d.recorded_at DESC""")]

def metrics(path):
    data=decisions(path)
    linked=[r for r in data if r["suggestion_id"] is not None]
    ai=[r for r in linked if r["suggestion_source"]=="ai"]
    generated=suggestions(path)
    def agreement(rows,field):
        return sum(r[field]==r["reviewed_category"] for r in rows)/len(rows) if rows else None
    return {"reviews":len(data),"linked_suggestion_reviews":len(linked),
        "ai_linked_reviews":len(ai),"completed_suggestions":len(generated),
        "fallbacks":sum(r["source"]=="rules" for r in generated),
        "rule_review_agreement":agreement(data,"rule_prediction"),
        "ai_review_agreement":agreement(ai,"suggested_category")}
