"""Compare all non-timing fields of two independent deterministic study executions.
Timeout outcomes are not normalized away; a mismatch is a real failure.
"""
import json,subprocess,sys,hashlib
from pathlib import Path
TIME_FIELDS={"elapsed_ms","p50_ms","p95_ms","elapsed_ms_difference"}
def normalize(x):
    if isinstance(x,dict):return {k:normalize(v) for k,v in x.items() if k not in TIME_FIELDS}
    if isinstance(x,list):return [normalize(v) for v in x]
    return x
def compare(a,b,label):
    if normalize(a)!=normalize(b):raise AssertionError("Non-timing mismatch: "+label)
def main():
    p=Path('reproduction-evidence');p.mkdir(exist_ok=True)
    failures=[]
    if True:
        commands=[("demo.json",["experiments.py","--output"]),("benchmark-results.json",["benchmark.py","--seed","2026","--cases","24","--output"]),("scale-v2-results.json",["scale_v2.py","--output"])]
        for name,cmd in commands:
            original=json.loads(Path(name).read_text())
            subprocess.run([sys.executable,*cmd,str(p/name)],check=True,stdout=subprocess.DEVNULL)
            repeated=json.loads((p/name).read_text())
            (p/("initial-"+name)).write_text(json.dumps(original,separators=(",",":"))+"\n")
            try:compare(original,repeated,name)
            except AssertionError:
                failures.append(name)
                a,b=normalize(original),normalize(repeated)
                def differences(a,b,path="$"):
                    if type(a)!=type(b):yield {"path":path,"first":a,"second":b}
                    elif isinstance(a,dict):
                        for k in sorted(set(a)|set(b)):
                            if k not in a or k not in b:yield {"path":path+"."+k,"first":a.get(k),"second":b.get(k)}
                            else:yield from differences(a[k],b[k],path+"."+k)
                    elif isinstance(a,list):
                        if len(a)!=len(b):yield {"path":path+".length","first":len(a),"second":len(b)}
                        else:
                            for i,(x,y) in enumerate(zip(a,b)):yield from differences(x,y,path+f"[{i}]")
                    elif a!=b:yield {"path":path,"first":a,"second":b}
                diff=list(differences(a,b))
                (p/("difference-"+name)).write_text(json.dumps(diff,separators=(",",":"))+"\n")
                print("NON_TIMING_REPRODUCTION=FAIL "+name+" differing fields="+str(len(diff)),flush=True)
            else:print("NON_TIMING_REPRODUCTION=PASS "+name,flush=True)
    if failures:raise AssertionError("Non-timing mismatch: "+", ".join(failures))
if __name__=="__main__":main()
