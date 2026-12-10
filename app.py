import argparse,json
from triage import ingest,metrics,evaluate,tickets,review
def main():
    p=argparse.ArgumentParser(description="FDE support triage")
    p.add_argument("--db",default="tickets.sqlite")
    s=p.add_subparsers(dest="cmd",required=True)
    for name in ("ingest","evaluate"): s.add_parser(name).add_argument("path")
    for name in ("metrics","queue"): s.add_parser(name)
    r=s.add_parser("review");r.add_argument("id");r.add_argument("category")
    a=p.parse_args()
    if a.cmd=="ingest": result=ingest(a.db,a.path)
    elif a.cmd=="evaluate": result=evaluate(a.path)
    elif a.cmd=="metrics": result=metrics(a.db)
    elif a.cmd=="queue": result=tickets(a.db)
    else: review(a.db,a.id,a.category);result={"reviewed":a.id}
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
