"""Local CRM interchange adapter; no external writes."""
import json
from pathlib import Path
from triage import tickets
def export_reviewed(db,destination):
    rows=[{"external_id":r["id"],"category":r["review"]} for r in tickets(db) if r["review"] is not None]
    path=Path(destination)
    with path.open("x",encoding="utf-8") as f:
        json.dump(rows,f,indent=2)
    return len(rows)
