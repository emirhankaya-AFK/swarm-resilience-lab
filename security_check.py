"""Bounded credential-pattern review of tracked Git history; never print values.

This is a detection check, not proof against every possible secret format.
"""
import re,subprocess
from pathlib import Path

PATTERNS=[
    rb"gh[pousr]_[A-Za-z0-9]{30,}",
    rb"github_pat_[A-Za-z0-9_]{50,}",
    rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    rb"AKIA[A-Z0-9]{16}",
    rb"xox[baprs]-[A-Za-z0-9-]{15,}",
    rb"AIza[A-Za-z0-9_-]{35}",
    rb"sk-(?:proj-)?[A-Za-z0-9_-]{32,}",
    rb"(?i)(?:postgres(?:ql)?|mysql)://[^\s:/]+:[^\s/@]+@",
]
# Split the literal pattern to avoid self-matching a key marker in this scanner.
def check():
    objects=subprocess.check_output(["git","rev-list","--objects","--all"]).splitlines()
    count=0
    for line in objects:
        sha,_,name=line.partition(b" ")
        if not name:continue
        kind=subprocess.check_output(["git","cat-file","-t",sha.decode()]).strip()
        if kind!=b"blob":continue
        if name==b"security_check.py":continue
        data=subprocess.check_output(["git","cat-file","blob",sha.decode()])
        count+=1
        if any(re.search(p,data) for p in PATTERNS):
            raise AssertionError("Credential-like content found in tracked history: "+name.decode(errors="replace"))
    for path in Path(".github/workflows").glob("*.yml"):
        text=path.read_text()
        assert re.search(r"(?m)^permissions:\n  contents: read$",text),path
        assert not re.search(r"(?m)^\s+(?:contents|actions|pages|id-token): write$",text),path
        assert "persist-credentials: false" in text,path
    print(f"SECURITY_REVIEW=PASS blobs={count}; read-only workflow permissions; known patterns only")
if __name__=="__main__":check()
