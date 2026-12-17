"""Offline, deterministic quality report for a versioned synthetic fixture."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from triage import CATEGORIES, classify

FIXTURE=Path(__file__).resolve().parent/"fixtures"/"synthetic_holdout_v1.csv"
MIN_ACCURACY=.95
MIN_RECALL=.90

def evaluate(path=FIXTURE,predict=classify,*,expected_sha=None):
    data=Path(path).read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if expected_sha is not None and digest!=expected_sha:
        raise ValueError("Evaluation fixture checksum mismatch")
    reader=csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    if reader.fieldnames!=["id","message","expected_category"]:
        raise ValueError("Invalid evaluation columns")
    matrix={actual:{pred:0 for pred in CATEGORIES} for actual in CATEGORIES}
    seen=set()
    messages=set()
    errors=[]
    for r in reader:
        key=(r.get("id") or "").strip()
        message=(r.get("message") or "").strip()
        expected=r.get("expected_category")
        if not key or key in seen or not message or message.casefold() in messages or expected not in CATEGORIES or None in r:
            raise ValueError("Invalid or duplicate evaluation example")
        seen.add(key)
        messages.add(message.casefold())
        result=predict(message)
        predicted=result[0] if isinstance(result,tuple) else result
        if predicted not in CATEGORIES:
            raise ValueError("Invalid predicted category")
        matrix[expected][predicted]+=1
        if expected!=predicted:
            errors.append({"id":key,"expected":expected,"predicted":predicted})
    if not seen or any(sum(row.values())==0 for row in matrix.values()):
        raise ValueError("Evaluation requires examples from all categories")
    per_class={}
    for cat in CATEGORIES:
        tp=matrix[cat][cat]
        support=sum(matrix[cat].values())
        predicted=sum(matrix[a][cat] for a in CATEGORIES)
        precision=tp/predicted if predicted else 0.0
        recall=tp/support
        f1=2*precision*recall/(precision+recall) if precision+recall else 0.0
        per_class[cat]={"support":support,"precision":precision,"recall":recall,"f1":f1}
    correct=len(seen)-len(errors)
    accuracy=correct/len(seen)
    return {"sha256":digest,"samples":len(seen),"correct":correct,"accuracy":accuracy,
        "per_class":per_class,"macro_f1":sum(x["f1"] for x in per_class.values())/len(CATEGORIES),
        "confusion_matrix":matrix,"errors":errors,
        "gate":{"minimum_accuracy":MIN_ACCURACY,"minimum_per_class_recall":MIN_RECALL,
            "passed":accuracy>=MIN_ACCURACY and all(x["recall"]>=MIN_RECALL for x in per_class.values())}}

def baseline_report():
    return evaluate(expected_sha=FIXTURE.with_suffix(".sha256").read_text().strip())

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-pass",action="store_true",help="Exit 2 if the proposed quality bar is missed")
    args=parser.parse_args()
    report=baseline_report()
    print(json.dumps(report,indent=2))
    if args.require_pass and not report["gate"]["passed"]:
        raise SystemExit(2)
