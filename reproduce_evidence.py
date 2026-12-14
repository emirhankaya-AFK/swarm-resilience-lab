"""Compare all non-timing fields of two independent deterministic study executions.
Timeout outcomes are not normalized away; a mismatch is a real failure.
"""
import json,subprocess,sys,tempfile
from pathlib import Path
TIME_FIELDS={"elapsed_ms","p50_ms","p95_ms","elapsed_ms_difference"}
def normalize(x):
    if isinstance(x,dict):return {k:normalize(v) for k,v in x.items() if k not in TIME_FIELDS}
    if isinstance(x,list):return [normalize(v) for v in x]
    return x
def compare(a,b,label):
    if normalize(a)!=normalize(b):raise AssertionError("Non-timing mismatch: "+label)
def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        commands=[("demo.json",["experiments.py","--output"]),("benchmark-results.json",["benchmark.py","--seed","2026","--cases","24","--output"]),("scale-v2-results.json",["scale_v2.py","--output"])]
        for name,cmd in commands:
            original=json.loads(Path(name).read_text())
            subprocess.run([sys.executable,*cmd,str(p/name)],check=True,stdout=subprocess.DEVNULL)
            compare(original,json.loads((p/name).read_text()),name)
            print("NON_TIMING_REPRODUCTION=PASS "+name,flush=True)
if __name__=="__main__":main()
