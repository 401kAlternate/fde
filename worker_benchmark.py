"""Isolated, same-host multi-process shadow worker capacity/reconciliation test."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import platform
import sqlite3
from contextlib import closing
import lifecycle as lc
import job_queue as q

def run(cases=1000,workers=4):
    if not 1<=cases<=10000 or not 1<=workers<=16:
        raise ValueError("Choose 1–10000 cases and 1–16 workers")
    with tempfile.TemporaryDirectory() as tmp:
        db=os.path.join(tmp,"worker.sqlite")
        start=time.perf_counter()
        for i in range(cases):
            lc.intake(db,str(i),"Synthetic refund request",async_shadow=True)
        enqueue_seconds=time.perf_counter()-start
        start=time.perf_counter()
        processes=[]
        results=[]
        try:
            for _ in range(workers):
                processes.append(subprocess.Popen([sys.executable,"shadow_worker.py","--db",db,"--drain"],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
            for proc in processes:
                output,error=proc.communicate(timeout=120)
                if proc.returncode!=0:
                    raise RuntimeError("Worker process failed")
                results.append(json.loads(output))
        finally:
            for proc in processes:
                if proc.poll() is None:
                    proc.kill()
                    proc.communicate()
        elapsed=time.perf_counter()-start
        totals=q.summary(db)
        with closing(lc.connect(db)) as c:
            predictions=c.execute("SELECT count(*) FROM shadow_predictions").fetchone()[0]
            attempts=c.execute("SELECT sum(attempts) FROM shadow_jobs").fetchone()[0]
            integrity=c.execute("PRAGMA integrity_check").fetchone()[0]
            case_ids={r[0] for r in c.execute("SELECT id FROM cases")}
            prediction_ids={r[0] for r in c.execute("SELECT case_id FROM shadow_predictions")}
            job_ids={r[0] for r in c.execute("SELECT case_id FROM shadow_jobs WHERE status='succeeded'")}
            pending=c.execute("SELECT count(*) FROM cases WHERE status='pending'").fetchone()[0]
        passed=(totals["succeeded"]==cases and predictions==cases and attempts==cases
                and pending==cases and case_ids==prediction_ids==job_ids and integrity=="ok"
                and sum(r.get("succeeded",0) for r in results)==cases
                and not any(totals[k] for k in ("queued","running","dead")))
        return {"cases":cases,"worker_processes":workers,"enqueue_seconds":enqueue_seconds,
            "drain_seconds":elapsed,"jobs_per_second":totals["succeeded"]/elapsed,
            "job_summary":totals,"worker_results":results,"total_attempts":attempts,
            "predictions":predictions,"pending_human_review":pending,"sqlite_integrity":integrity,
            "gate_passed":passed,"environment":{"python":platform.python_version(),
            "sqlite":sqlite3.sqlite_version,"logical_cpus":os.cpu_count(),"platform":platform.platform()},
            "scope":"separate local worker processes, fresh SQLite database, synthetic offline shadow inference; no network or external side effects"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cases",type=int,default=1000)
    p.add_argument("--workers",type=int,default=4)
    args=p.parse_args()
    result=run(args.cases,args.workers)
    print(json.dumps(result,indent=2))
    if not result["gate_passed"]: raise SystemExit(2)
