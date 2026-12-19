"""Isolated concurrent HTTP lifecycle benchmark; never targets a deployed service."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import math
import os
import platform
import secrets
import socket
import statistics
import tempfile
import threading
import time
from unittest.mock import patch
import httpx
import uvicorn
import lifecycle as lc
from api import app

def percentile(values,p):
    if not values:
        return None
    return sorted(values)[max(0,math.ceil(len(values)*p)-1)]

def inspect(path,created,resolved):
    with closing(lc.connect(path)) as c:
        states={r["id"]:r["status"] for r in c.execute("SELECT id,status FROM cases")}
        outbox={r["case_id"]:r["body"] for r in c.execute("SELECT case_id,body FROM notification_outbox")}
        event_rows={}
        for row in c.execute("SELECT case_id,action FROM case_events ORDER BY event_id"):
            event_rows.setdefault(row["case_id"],[]).append(row["action"])
        tables={table:set(r[0] for r in c.execute(f"SELECT case_id FROM {table}"))
                for table in ("assignments","review_decisions","shadow_predictions")}
        unavailable=c.execute("SELECT count(*) FROM shadow_predictions WHERE attention='unavailable'").fetchone()[0]
        actual_resolved={k for k,v in states.items() if v=="resolved"}
        integrity=c.execute("PRAGMA integrity_check").fetchone()[0]
        mode=c.execute("PRAGMA journal_mode").fetchone()[0]
        return {"case_rows":len(states),"resolved_rows":len(actual_resolved),
                "outbox_rows":len(outbox),"event_rows":sum(map(len,event_rows.values())),
                "assignment_rows":len(tables["assignments"]),
                "review_decision_rows":len(tables["review_decisions"]),
                "shadow_prediction_rows":len(tables["shadow_predictions"]),
                "shadow_unavailable":unavailable,
                "lost_acknowledged_intakes":len(created-set(states)),
                "lost_acknowledged_resolutions":len(resolved-actual_resolved),
                "unacknowledged_case_rows":len(set(states)-created),
                "unacknowledged_resolutions":len(actual_resolved-resolved),
                "outbox_mismatches":len(set(outbox)^actual_resolved)+sum(body!="Synthetic resolution" for body in outbox.values()),
                "event_mismatches":sum(event_rows.get(k)!=["intake","approved","resolved"] for k in actual_resolved),
                "assignment_mismatches":len(tables["assignments"]^actual_resolved),
                "review_mismatches":len(tables["review_decisions"]^actual_resolved),
                "shadow_mismatches":len(tables["shadow_predictions"]^set(states)),
                "sqlite_integrity":integrity,"journal_mode":mode}

def run(cases=1000,clients=20):
    if not 1<=cases<=10000 or not 1<=clients<=100 or clients>cases:
        raise ValueError("Use 1–10,000 cases and 1–100 clients (not more than cases)")
    token=secrets.token_urlsafe(24)
    with tempfile.TemporaryDirectory() as tmp:
        db=os.path.join(tmp,"load.sqlite")
        # Prepare the empty database outside the timed workload.
        with closing(lc.connect(db)): pass
        with socket.socket() as sock, patch.dict(os.environ,{"FDE_DB":db,"FDE_API_TOKEN":token,
                "FDE_INTAKE_TOKEN":"","FDE_OPERATOR_TOKEN":"","FDE_REPORT_TOKEN":"","RELAY_SHADOW_ASYNC":"0"}):
            sock.bind(("127.0.0.1",0))
            sock.listen(128)
            address=f"http://127.0.0.1:{sock.getsockname()[1]}"
            server=uvicorn.Server(uvicorn.Config(app,log_level="critical",access_log=False,loop="asyncio"))
            thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
            thread.start()
            try:
                deadline=time.monotonic()+10
                while not server.started and thread.is_alive() and time.monotonic()<deadline:
                    time.sleep(.01)
                if not server.started:
                    raise RuntimeError("Local benchmark server failed to start")
                barrier=threading.Barrier(clients)
                def worker(index):
                    durations=[]
                    lifecycle_latencies=[]
                    failures=Counter()
                    created=set()
                    resolved=set()
                    with httpx.Client(base_url=address,headers={"Authorization":"Bearer "+token},
                                      timeout=30,trust_env=False) as client:
                        barrier.wait(timeout=30)
                        def request(stage,url,payload,expected):
                            start=time.perf_counter()
                            try:
                                response=client.post(url,json=payload)
                                if response.status_code!=expected:
                                    failures[f"{stage}:HTTP_{response.status_code}"]+=1
                                    return None
                                return response.json()
                            except Exception as exc:
                                failures[f"{stage}:{type(exc).__name__}"]+=1
                                return None
                            finally:
                                durations.append((stage,(time.perf_counter()-start)*1000))
                        for _ in range(index,cases,clients):
                            t=time.perf_counter()
                            row=request("intake","/v2/cases",{"message":"Synthetic refund request"},201)
                            if row is None: continue
                            key=row["id"]
                            created.add(key)
                            if request("approve",f"/v2/cases/{key}/approve",{"category":"billing","owner":"Load operator"},200) is None: continue
                            if request("resolve",f"/v2/cases/{key}/resolve",{"resolution":"Synthetic resolution"},200) is None: continue
                            resolved.add(key)
                            lifecycle_latencies.append((time.perf_counter()-t)*1000)
                    return durations,lifecycle_latencies,failures,created,resolved
                start=time.perf_counter()
                cpu_start=time.process_time()
                with ThreadPoolExecutor(max_workers=clients) as pool:
                    results=list(pool.map(worker,range(clients)))
                cpu_seconds=time.process_time()-cpu_start
                elapsed=time.perf_counter()-start
            finally:
                server.should_exit=True
                thread.join(timeout=30)
                if thread.is_alive():
                    raise RuntimeError("Benchmark server did not stop")
        stage_latencies={stage:[] for stage in ("intake","approve","resolve")}
        all_lifecycles=[]
        failures=Counter()
        created=set()
        resolved=set()
        for durations,latencies,errors,acknowledged,completed in results:
            for stage,value in durations: stage_latencies[stage].append(value)
            all_lifecycles.extend(latencies)
            failures.update(errors)
            created.update(acknowledged)
            resolved.update(completed)
        all_requests=[value for values in stage_latencies.values() for value in values]
        evidence=inspect(db,created,resolved)
        consistency=all(evidence[k]==0 for k in ("lost_acknowledged_intakes","lost_acknowledged_resolutions",
            "unacknowledged_case_rows","unacknowledged_resolutions","outbox_mismatches","event_mismatches",
            "assignment_mismatches","review_mismatches","shadow_mismatches","shadow_unavailable"))
        gate=(len(resolved)==cases and not failures and consistency and evidence["sqlite_integrity"]=="ok"
              and len(all_requests)==3*cases and percentile(all_requests,.95)<500
              and evidence["case_rows"]==evidence["resolved_rows"]==cases)
        return {"requested_cases":cases,"concurrent_clients":clients,"acknowledged_intakes":len(created),
                "acknowledged_resolutions":len(resolved),"request_count":len(all_requests),
                "elapsed_seconds":elapsed,"cases_per_second":len(resolved)/elapsed,
                "process_cpu_seconds":cpu_seconds,"request_p50_ms":statistics.median(all_requests) if all_requests else None,
                "request_p95_ms":percentile(all_requests,.95),"request_p99_ms":percentile(all_requests,.99),
                "stage_p95_ms":{k:percentile(v,.95) for k,v in stage_latencies.items()},
                "lifecycle_p95_ms":percentile(all_lifecycles,.95),"failures":dict(failures),
                "integrity":evidence,"gate_passed":gate,
                "environment":{"python":platform.python_version(),"platform":platform.platform(),
                                "logical_cpus":os.cpu_count(),"sqlite":__import__("sqlite3").sqlite_version},
                "scope":"single-process Uvicorn + real loopback HTTP, 3 sequential requests per case per client; temporary SQLite, synthetic local shadow inference, no live model, webhooks, CRM or WAN"}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases",type=int,default=1000)
    parser.add_argument("--clients",type=int,default=20)
    parser.add_argument("--require-pass",action="store_true")
    args=parser.parse_args()
    result=run(args.cases,args.clients)
    print(json.dumps(result,indent=2))
    if args.require_pass and not result["gate_passed"]: raise SystemExit(2)
