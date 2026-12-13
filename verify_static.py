"""Byte-for-byte static release verification. No backend or paid hosting."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
from urllib.parse import urlsplit,urljoin
PUBLIC="https://emirhankaya-afk.github.io/swarm-resilience-lab/"
ASSETS=("index.html","app.js","style.css","web_planner.mjs","web_worker.mjs","demo.json")

def digest(data):return hashlib.sha256(data).hexdigest()
def verify(root,base):
    root=Path(root);u=urlsplit(base)
    if base!=PUBLIC and not (u.scheme=="http" and u.hostname=="127.0.0.1" and u.port and u.path=="/"):
        raise ValueError("Only the project Pages URL or a local test server is allowed")
    rows=[]
    for name in ASSETS:
        expected=(root/name).read_bytes()
        url=urljoin(base,name)
        request=urllib.request.Request(url,headers={"Accept-Encoding":"identity","Cache-Control":"no-cache","User-Agent":"Swarm-Resilience-Lab release verification"})
        with urllib.request.urlopen(request,timeout=20) as r:
            if r.status!=200 or urlsplit(r.geturl()).netloc!=u.netloc or urlsplit(r.geturl()).path!=urlsplit(url).path:
                raise AssertionError(f"Unexpected response for {name}")
            actual=r.read(len(expected)+1)
        if digest(actual)!=digest(expected):raise AssertionError(f"Deployed file differs: {name}")
        rows.append({"path":name,"http_status":200,"sha256":digest(actual),"bytes":len(actual)})
    return {"base":base,"assets":rows,"verified":True}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--url",default=PUBLIC);p.add_argument("--root",default=".");p.add_argument("--output",default="release-static-evidence.json")
    a=p.parse_args();r=verify(a.root,a.url);Path(a.output).write_text(json.dumps(r,indent=2)+"\n");print("STATIC_RELEASE=PASS "+json.dumps(r))
