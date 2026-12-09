import argparse,json,secrets
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from triage import ingest,tickets,review,metrics,evaluate
HTML="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Support Triage Lab</title><style>body{font:16px system-ui;max-width:900px;margin:40px auto;padding:16px}article{border:1px solid #ccc;padding:16px;margin:12px 0;border-radius:8px}button,select,input{padding:8px;margin:4px}</style><h1>Support Triage Lab</h1><p>Local demo. Rule-based predictions require human review.</p><label>Review token <input id="token" type=password></label><pre id="metrics"></pre><div id="queue"></div><p id="notice"></p><script>
const el=id=>document.getElementById(id);
async function load(){
el('metrics').textContent=JSON.stringify(await fetch('/metrics').then(r=>r.json()),null,2);
el('queue').replaceChildren();
for(const t of await fetch('/tickets').then(r=>r.json())){
const a=document.createElement('article'),p=document.createElement('p');p.textContent=t.id+' | '+t.message+' | '+t.prediction+' ('+t.reason+')';a.append(p);
if(t.review){a.append(document.createTextNode('Reviewed: '+t.review));}else{
const s=document.createElement('select');for(const c of ['billing','technical','general']){const o=new Option(c,c);o.selected=c===t.prediction;s.add(o)}
const b=document.createElement('button');b.textContent='Review';b.onclick=async()=>{try{const r=await fetch('/review',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+el('token').value},body:JSON.stringify({id:t.id,category:s.value})});if(!r.ok)throw Error((await r.json()).error);await load()}catch(e){el('notice').textContent=e.message}};a.append(s,b)}el('queue').append(a)}}
load().catch(e=>el('notice').textContent=e.message)
</script>"""
def handler(db,token):
    class H(BaseHTTPRequestHandler):
        def send(self,status,data,html=False):
            b=(data if html else json.dumps(data)).encode()
            self.send_response(status);self.send_header("Content-Type","text/html; charset=utf-8" if html else "application/json");self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if self.path=="/": return self.send(200,HTML,True)
            if self.path=="/metrics": return self.send(200,metrics(db))
            if self.path=="/tickets": return self.send(200,tickets(db))
            self.send(404,{"error":"not found"})
        def do_POST(self):
            if self.path!="/review": return self.send(404,{"error":"not found"})
            if not secrets.compare_digest(self.headers.get("Authorization",""),"Bearer "+token): return self.send(403,{"error":"Invalid token"})
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=4096: raise ValueError("Invalid size")
                p=json.loads(self.rfile.read(n))
                if not isinstance(p,dict) or not isinstance(p.get("id"),str): raise ValueError("Invalid payload")
                review(db,p["id"],p.get("category"));self.send(200,{"ok":True})
            except (ValueError,TypeError,KeyError) as e: self.send(400,{"error":str(e)})
    return H
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",default="tickets.sqlite");s=p.add_subparsers(dest="cmd",required=True)
    for cmd in ["ingest","evaluate"]: s.add_parser(cmd).add_argument("csv")
    s.add_parser("metrics");s.add_parser("serve")
    a=p.parse_args()
    if a.cmd=="serve":
        token=secrets.token_urlsafe(24);print("http://127.0.0.1:8765 | Review token:",token,flush=True)
        with ThreadingHTTPServer(("127.0.0.1",8765),handler(a.db,token)) as server: server.serve_forever()
    else: print(json.dumps(ingest(a.csv,a.db) if a.cmd=="ingest" else evaluate(a.csv) if a.cmd=="evaluate" else metrics(a.db),indent=2))
if __name__=="__main__": main()
