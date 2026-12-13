"""Bounded Moving AI subset evaluation. Fetch official archives; never extract paths."""
import hashlib,io,json,re,urllib.request,zipfile
from pathlib import Path
from collections import Counter
from planner import Grid,cbs,prioritized
from audit_v2 import path_valid
from scale_v2 import deadline_call,percentile

BASE="https://movingai.com/benchmarks/mapf/"
MAPS=("empty-16-16","random-32-32-10")
COUNTS=(2,4,8,12)
HORIZON=128
LIMIT=.35
NODE_LIMIT=150

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Swarm-Resilience-Lab research benchmark"}),timeout=30) as r:
        data=r.read(5_000_001)
    if len(data)>5_000_000:raise ValueError("Archive exceeds bound")
    return data

def members(data,suffix):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos=[i for i in z.infolist() if not i.is_dir() and i.filename.endswith(suffix)]
        if not infos or len(infos)>100 or sum(i.file_size for i in infos)>20_000_000:raise ValueError("Unexpected archive")
        return {i.filename:z.read(i).decode("utf-8") for i in infos}

def parse_map(raw):
    lines=raw.splitlines()
    if len(lines)<5 or lines[0].strip()!="type octile" or lines[3].strip()!="map":raise ValueError("Invalid map header")
    h=int(lines[1].split()[1]);w=int(lines[2].split()[1]);rows=lines[4:]
    if len(rows)!=h or any(len(s)!=w for s in rows):raise ValueError("Invalid map dimensions")
    if any(c not in ".@OTSWG" for row in rows for c in row):raise ValueError("Unknown terrain")
    # Four-neighbor unit-cost subset: only '.' and 'G' traversable, no diagonal distance claims.
    return Grid(w,h,frozenset((x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c not in ".G"))

def parse_scenario(raw,grid,mapname):
    lines=raw.splitlines()
    if not lines or lines[0].strip()!="version 1":raise ValueError("Invalid scenario header")
    rows=[]
    for line in lines[1:]:
        fields=line.split()
        if len(fields)!=9 or Path(fields[1]).name!=mapname+".map":raise ValueError("Unexpected scenario row")
        w,h,sx,sy,gx,gy=map(int,fields[2:8])
        if (w,h)!=(grid.width,grid.height):raise ValueError("Scenario/map mismatch")
        rows.append(((sx,sy),(gx,gy)))
    return rows

def run():
    data=[]
    for name in MAPS:
        mu=BASE+name+".map.zip";su=BASE+name+".map-scen-random.zip"
        mb,sb=fetch(mu),fetch(su)
        mm=members(mb,".map");ss=members(sb,".scen")
        if len(mm)!=1:raise ValueError("Unexpected map archive")
        grid=parse_map(next(iter(mm.values())))
        # Fixed first three numbered random scenario files; no outcome-based selection.
        ordered=sorted(ss,key=lambda x:int(re.search(r"(\d+)\.scen$",x).group(1)))[:3]
        if len(ordered)!=3:raise ValueError("Missing scenario files")
        cases=[]
        for filename in ordered:
            rows=parse_scenario(ss[filename],grid,name)
            for n in COUNTS:
                if len(rows)<n:raise ValueError("Insufficient agents")
                s=[p[0] for p in rows[:n]];t=[p[1] for p in rows[:n]]
                valid=len(set(s))==n and len(set(t))==n and all(grid.free(p) for p in s+t)
                reports={}
                for policy in (("cbs","priority") if len(cases)%2==0 else ("priority","cbs")):
                    if not valid:
                        reports[policy]={"status":"invalid_external_endpoints","elapsed_ms":None,"cost":None,"makespan":None};continue
                    fn=(lambda:cbs(grid,s,t,horizon=HORIZON,node_limit=NODE_LIMIT)) if policy=="cbs" else (lambda:prioritized(grid,s,t,horizon=HORIZON))
                    r,ms,to=deadline_call(fn,LIMIT)
                    solved=not to and r.status=="solved"
                    if solved:assert path_valid(grid,s,t,r.paths,HORIZON)
                    reports[policy]={"status":"timeout" if to else r.status,"elapsed_ms":ms,"cost":r.cost if solved else None,"makespan":r.makespan if solved else None,"paths":r.paths if solved else None}
                cases.append({"scenario":filename,"agents":n,"rows":"1-"+str(n),"reports":reports})
        data.append({"map":name,"map_url":mu,"scenario_url":su,"map_sha256":hashlib.sha256(mb).hexdigest(),"scenario_sha256":hashlib.sha256(sb).hexdigest(),"size":[grid.width,grid.height],"cases":cases})
    summary={}
    for p in ("cbs","priority"):
        rr=[c["reports"][p] for d in data for c in d["cases"]];times=[r["elapsed_ms"] for r in rr if r["elapsed_ms"] is not None]
        summary[p]={"attempts":len(rr),"solved":sum(r["status"]=="solved" for r in rr),"outcomes":dict(Counter(r["status"] for r in rr)),"p50_ms":percentile(times,.5),"p95_ms":percentile(times,.95)}
    assert sum(x["attempts"] for x in summary.values())==48
    return {"protocol":{"horizon":HORIZON,"deadline_s":LIMIT,"cbs_nodes":NODE_LIMIT,"movement":"four-neighbor","selection":"first 3 numbered random files; first 2/4/8/12 rows"},"summary":summary,"datasets":data}

if __name__=="__main__":
    result=run();Path("external-benchmark-results.json").write_text(json.dumps(result,indent=2)+"\n")
    print("EXTERNAL_BENCHMARK="+json.dumps({"protocol":result["protocol"],"summary":result["summary"],"datasets":[{k:v for k,v in d.items() if k!="cases"} for d in result["datasets"]]},separators=(",",":")))
