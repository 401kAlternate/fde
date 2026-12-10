"""Explicit opt-in benchmark; synthetic tickets only."""
import argparse,csv,json,time,statistics
from triage import classify,CATEGORIES
from ai_classifier import classify_ai
def benchmark(path,predict):
    with open(path,encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
    if not rows or any(r.get("expected_category") not in CATEGORIES for r in rows): raise ValueError("Invalid dataset")
    matrix={a:{b:0 for b in (*CATEGORIES,"failure")} for a in CATEGORIES}
    latencies=[]; failures=correct=0
    for row in rows:
        start=time.perf_counter()
        try:
            result=predict(row["message"])
            if result not in CATEGORIES: raise ValueError("Invalid category")
        except Exception:
            result="failure"; failures+=1
        latencies.append((time.perf_counter()-start)*1000)
        expected=row["expected_category"];matrix[expected][result]+=1
        correct+=result==expected
    ordered=sorted(latencies)
    import math
    return {"samples":len(rows),"correct":correct,"accuracy":correct/len(rows),"failures":failures,"mean_ms":statistics.mean(latencies),"p95_ms":ordered[math.ceil(.95*len(rows))-1],"confusion_matrix":matrix}
def main():
    p=argparse.ArgumentParser();p.add_argument("--dataset",default="evaluation.csv");p.add_argument("--ai",action="store_true");p.add_argument("--allow-external",action="store_true")
    a=p.parse_args()
    if a.ai and not a.allow_external: p.error("AI requires explicit authorization to send synthetic data")
    report={"rules":benchmark(a.dataset,lambda s:classify(s)[0])}
    if a.ai: report["ai"]=benchmark(a.dataset,classify_ai)
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
