"""Compare actual original and repeated CI ZIP archives, without hiding timeouts.
Usage: python compare_archives.py original.zip repeat.zip
"""
import hashlib,json,sys,zipfile
from reproduce_evidence import normalize
FILES=("demo.json","benchmark-results.json","audit-results.json","scale-v2-results.json")
def differences(a,b,path="$"):
    if type(a)!=type(b):yield path
    elif isinstance(a,dict):
        for k in sorted(set(a)|set(b)):
            if k not in a or k not in b:yield path+"."+k
            else:yield from differences(a[k],b[k],path+"."+k)
    elif isinstance(a,list):
        if len(a)!=len(b):yield path+".length"
        else:
            for i,(x,y) in enumerate(zip(a,b)):yield from differences(x,y,path+f"[{i}]")
    elif a!=b:yield path
def compare_archives(first,second):
    result={}
    with zipfile.ZipFile(first) as a,zipfile.ZipFile(second) as b:
        for name in FILES:
            x,y=a.read(name),b.read(name)
            u,v=json.loads(x),json.loads(y)
            diff=list(differences(normalize(u),normalize(v)))
            row={"original_sha256":hashlib.sha256(x).hexdigest(),"repeat_sha256":hashlib.sha256(y).hexdigest(),"equal":not diff,"differing_fields":len(diff),"paths":diff}
            if name=="scale-v2-results.json":
                transitions=[]
                for mode,m in u["modes"].items():
                    for ca,cb in zip(m["cases"],v["modes"][mode]["cases"],strict=True):
                        assert ca["id"]==cb["id"]
                        rb={r["policy"]:r for r in cb["runs"]}
                        for r in ca["runs"]:
                            s=rb[r["policy"]]
                            if r["status"]!=s["status"]:transitions.append({"id":ca["id"],"policy":r["policy"],"original":r["status"],"repeat":s["status"]})
                row["changed_outcomes"]=transitions
            result[name]=row
    return result
if __name__=="__main__":
    r=compare_archives(sys.argv[1],sys.argv[2])
    print(json.dumps(r,indent=2))
    sys.exit(0 if all(x["equal"] for x in r.values()) else 1)
