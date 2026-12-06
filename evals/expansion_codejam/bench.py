"""Prepare and grade frozen Code Jam tasks using only Python's standard library."""
import argparse
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(kind, key):
    return json.loads(gzip.decompress((ROOT/kind/(key+".json.gz")).read_bytes()))


def verify():
    raw = (ROOT/"manifest.json").read_bytes()
    m = json.loads(raw)
    for name, expected in m["files_sha256"].items():
        if digest((ROOT/name).read_bytes()) != expected:
            raise ValueError("source hash mismatch: "+name)
    for key,r in m["tasks"].items():
        for kind in ["public","evaluator"]:
            if digest((ROOT/kind/(key+".json.gz")).read_bytes()) != r[kind+"_sha256"]:
                raise ValueError("fixture hash mismatch: "+key)
    return m


class Statement(HTMLParser):
    def __init__(self):
        super().__init__()
        self.body, self.parts = False, []
    def handle_starttag(self,tag,attrs):
        if tag=="body":
            self.body=True
        if not self.body:
            return
        if tag in ("h1","h2","h3","h4","h5","p","tr","div","pre","ul","br"):
            self.parts.append("\n")
        if tag=="li":
            self.parts.append("\n* ")
        if tag in ("sup","sub"):
            self.parts.append("^(" if tag=="sup" else "_(")
        if tag=="td":
            self.parts.append(" ")
    def handle_endtag(self,tag):
        if tag=="body":
            self.body=False
        if not self.body:
            return
        if tag in ("sup","sub"):
            self.parts.append(")")
        if tag in ("p","h1","h2","h3","h4","h5","pre","li","tr"):
            self.parts.append("\n")
    def handle_data(self,data):
        if self.body:
            self.parts.append(data)


def prepare(key, path, manifest):
    if key not in manifest["tasks"]:
        raise ValueError("unknown problem: "+key)
    public = load("public",key)
    path.mkdir(parents=True,exist_ok=False)
    source=public["statement"]
    (path/"problem.html").write_text(source,encoding="utf-8")
    p=Statement()
    p.feed(source)
    txt=re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+","\n\n","".join(p.parts)).strip()
    (path/"ISSUE.md").write_text("Implement solution.py using standard input/output. The original formatted statement is in problem.html.\n\n"+txt+"\n",encoding="utf-8")
    for i,g in enumerate(public["sample"],1):
        (path/f"sample-{i}.in").write_bytes(g["input"].encode())
        (path/f"sample-{i}.ans").write_bytes(g["answer"].encode())


def lines(text):
    return [s.strip() for s in text.splitlines() if s.strip()]


def equivalent(want, actual):
    pattern=r"case\s*#\s*(\d+)\s*:\s*(.+)"
    a,b=(re.fullmatch(pattern,t,re.IGNORECASE) for t in (want,actual))
    if not a or not b or int(a[1])!=int(b[1]):
        return False
    expected, candidate = a[2], b[2]
    if re.fullmatch(r"-?\d+",expected):
        try:
            number=Decimal(candidate)
            return number.is_finite() and number==Decimal(expected)
        except (InvalidOperation, ValueError):
            return False
    return expected.casefold().split()==candidate.casefold().split()


def group(work, g, timeout):
    expected=lines(g["answer"])
    base=dict(group=g["input_file"],cases=g["cases"],matching=0,accepted=False)
    # Use the script directory for local helper imports and a fresh subprocess per official set.
    cmd=[sys.executable,"-I","-B","-c",
         "import os,runpy,sys;sys.path.insert(0,os.getcwd());runpy.run_path('solution.py',run_name='__main__')"]
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            proc=subprocess.run(cmd,cwd=work,input=g["input"].encode(),stdout=out,stderr=err,timeout=timeout)
        except subprocess.TimeoutExpired:
            return {**base,"status":"timeout"}
        if proc.returncode:
            err.seek(0)
            return {**base,"status":"runtime_error","stderr":err.read(1000).decode("utf-8","replace")}
        out.seek(0,2)
        if out.tell()>max(1_000_000,20*len(g["answer"])):
            return {**base,"status":"excess_output"}
        out.seek(0)
        try:
            output=lines(out.read().decode("utf-8"))
        except UnicodeError:
            return {**base,"status":"invalid_text"}
    count=sum(equivalent(a,b) for a,b in zip(expected,output))
    ok=count==len(output)==len(expected)
    return {**base,"matching":count,"accepted":ok,"status":"accepted" if ok else "incorrect"}


def grade(key,work,m):
    if key not in m["tasks"]:
        raise ValueError("unknown problem: "+key)
    samples=load("public",key)["sample"]
    hidden=load("evaluator",key)
    def run(g):
        if not (work/"solution.py").is_file():
            return dict(group=g["input_file"],cases=g["cases"],matching=0,accepted=False,status="missing_solution")
        return group(work,g,m["timeout_seconds_per_group"])
    public=[run(g) for g in samples]
    secret=[run(g) for g in hidden]
    return dict(task=key,accepted=all(g["accepted"] for g in secret),sample=public,secret=secret,
                secret_groups=len(secret),secret_groups_passed=sum(g["accepted"] for g in secret),
                secret_cases=sum(g["cases"] for g in secret),secret_cases_matching=sum(g["matching"] for g in secret))


def preflight(m):
    report={}
    for key in m["tasks"]:
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)
            samples=load("public",key)["sample"]
            secret=load("evaluator",key)
            def oracle(groups):
                answers={digest(g["input"].encode()):g["answer"] for g in groups}
                (work/"solution.py").write_text(
                    "import hashlib,sys\nanswers="+repr(answers)+"\n"
                    "sys.stdout.write(answers.get(hashlib.sha256(sys.stdin.buffer.read()).hexdigest(),'invalid'))\n")
            oracle(samples+secret)
            green=grade(key,work,m)
            oracle(samples)
            red=grade(key,work,m)
            report[key]=dict(official_replay_passed=green["accepted"] and all(g["accepted"] for g in green["sample"]),
                             sample_only_secret_groups_passed=red["secret_groups_passed"],
                             sample_only_public_passed=all(g["accepted"] for g in red["sample"]))
    return dict(tasks=len(report),secret_groups=sum(t["secret_groups"] for t in m["tasks"].values()),
                secret_case_instances=sum(t["secret_cases"] for t in m["tasks"].values()),
                sample_groups=sum(t["sample_groups"] for t in m["tasks"].values()),
                sample_case_instances=sum(t["sample_cases"] for t in m["tasks"].values()),
                manifest_sha256=digest((ROOT/"manifest.json").read_bytes()),
                verified=all(v["official_replay_passed"] and v["sample_only_public_passed"]
                             and v["sample_only_secret_groups_passed"]==0 for v in report.values()),results=report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    for name in ["preflight","verify"]:
        sub.add_parser(name)
    for name in ["prepare","grade","prepare-batch","grade-batch"]:
        c=sub.add_parser(name)
        c.add_argument("key")
        c.add_argument("work",type=Path)
    a=parser.parse_args()
    m=verify()
    if a.cmd=="preflight":
        result=preflight(m)
    elif a.cmd=="verify":
        result=dict(tasks=len(m["tasks"]),batches=len(m["batches"]),verified=True,
                    manifest_sha256=digest((ROOT/"manifest.json").read_bytes()))
    elif a.cmd=="prepare":
        prepare(a.key,a.work,m)
        result=dict(task=a.key,workspace=str(a.work))
    elif a.cmd=="grade":
        result=grade(a.key,a.work,m)
    elif a.cmd=="prepare-batch":
        keys=m["batches"][a.key]
        a.work.mkdir(parents=True,exist_ok=False)
        for k in keys:
            prepare(k,a.work/k,m)
        shutil.copyfile(ROOT/"frame.txt",a.work/"INSTRUCTIONS.txt")
        result=dict(batch=a.key,tasks=keys,workspace=str(a.work))
    else:
        result={k:grade(k,a.work/k,m) for k in m["batches"][a.key]}
    print(json.dumps(result,indent=2,sort_keys=True))
    if a.cmd=="preflight" and not result["verified"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
