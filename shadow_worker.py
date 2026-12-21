"""Run a same-host local inference worker over a shared Relay SQLite file."""
import argparse
from collections import Counter
import json
import os
import time
import candidate_classifier as candidate
import job_queue

def run_once(path,predictor=None,clock=None,lease_seconds=30):
    if os.environ.get("RELAY_SHADOW_PAUSED")=="1":
        return "paused"
    predict=prediction_function(predictor)
    def stamp(): return None if clock is None else clock()
    job=job_queue.claim(path,now=stamp(),lease_seconds=lease_seconds)
    if job is None:
        return "idle"
    if job["model_version"]!=candidate.VERSION:
        return job_queue.fail(path,job,now=stamp(),code="model_version_mismatch")
    try:
        result=predict(job["message"])
        job_queue._valid_result(job,result)
    except Exception:
        # No customer text, raw exception details or external data in receipts.
        return job_queue.fail(path,job,now=stamp())
    return "succeeded" if job_queue.complete(path,job,result,now=stamp()) else "stale"

def prediction_function(predictor):
    return predictor if predictor is not None else candidate.predict

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",default=os.environ.get("FDE_DB","tickets.sqlite"))
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--once",action="store_true")
    mode.add_argument("--drain",action="store_true",help="Process currently claimable work and exit")
    parser.add_argument("--poll-seconds",type=float,default=1)
    parser.add_argument("--lease-seconds",type=int,default=30)
    args=parser.parse_args()
    if not 0.1<=args.poll_seconds<=60 or not 1<=args.lease_seconds<=300:
        parser.error("Invalid poll or lease duration")
    counts=Counter()
    try:
        while True:
            status=run_once(args.db,lease_seconds=args.lease_seconds)
            counts[status]+=1
            if args.once or (args.drain and status in ("idle","paused")):
                break
            if status in ("idle","paused"):
                time.sleep(args.poll_seconds)
    except KeyboardInterrupt:
        pass
    print(json.dumps(dict(counts)))

if __name__=="__main__":
    main()
