import argparse,tempfile,time,statistics,os,json
import lifecycle as lc

def run(n):
    if not 1<=n<=10000: raise ValueError("Choose 1 to 10000 cases")
    durations=[]
    with tempfile.TemporaryDirectory() as d:
        db=os.path.join(d,"pilot.sqlite")
        start=time.perf_counter()
        for i in range(n):
            t=time.perf_counter()
            key=str(i)
            lc.intake(db,key,"refund")
            lc.approve(db,key,"billing","Benchmark operator")
            lc.resolve(db,key,"Synthetic resolution")
            durations.append((time.perf_counter()-t)*1000)
        elapsed=time.perf_counter()-start
        assert lc.summary(db)["resolved"]==n
        return {"cases":n,"elapsed_seconds":elapsed,"cases_per_second":n/elapsed,"median_ms":statistics.median(durations),"p95_ms":sorted(durations)[max(0,(95*n+99)//100-1)],"scope":"serial local SQLite; no network or AI"}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--cases",type=int,default=100)
    print(json.dumps(run(p.parse_args().cases),indent=2))
