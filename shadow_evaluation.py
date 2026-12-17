"""Compare frozen incumbent and shadow classifier on versioned synthetic sets."""
import csv
import hashlib
import json
from pathlib import Path
import evaluation_lab
import candidate_classifier as candidate
from triage import classify

CHALLENGE=Path(__file__).resolve().parent/"fixtures"/"synthetic_challenge_v2.csv"

def fixture_messages(path):
    with Path(path).open(encoding="utf-8",newline="") as f:
        return {r["message"].strip().casefold() for r in csv.DictReader(f)}

def compare():
    # Fail if any exact normalized development example appears in either challenge.
    development=fixture_messages(candidate.DEVELOPMENT)
    if development & (fixture_messages(CHALLENGE)|fixture_messages(evaluation_lab.FIXTURE)):
        raise ValueError("Development/evaluation overlap")
    results={}
    for name,path in (("regression_v1",evaluation_lab.FIXTURE),("challenge_v2",CHALLENGE)):
        digest=path.with_suffix(".sha256").read_text().strip()
        old=evaluation_lab.evaluate(path,classify,expected_sha=digest)
        new=evaluation_lab.evaluate(path,candidate.classify,expected_sha=digest)
        attention={}
        with path.open(encoding="utf-8",newline="") as f:
            for row in csv.DictReader(f):
                reason=candidate.predict(row["message"])["attention"]
                attention[reason]=attention.get(reason,0)+1
        results[name]={"incumbent":old,"candidate":new,
                       "delta_accuracy":new["accuracy"]-old["accuracy"],
                       "candidate_attention":attention}
    return {"candidate_version":candidate.VERSION,
            "development_sha256":hashlib.sha256(candidate.DEVELOPMENT.read_bytes()).hexdigest(),
            "datasets":results,"deployment_mode":"shadow_only"}

if __name__=="__main__":
    print(json.dumps(compare(),indent=2))
