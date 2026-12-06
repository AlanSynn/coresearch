"""Rebuild the benchmark from the pinned official archive or its indexed blobs."""
import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "source-index.json"


def selected(index):
    def rank(task):
        return hashlib.sha256((index["seed"] + "\0" + task).encode()).digest()
    groups = [sorted((t for t in index["eligible"] if t.split("/")[1] == stage), key=rank)
              [:index["quota_per_stratum"]] for stage in index["strata"]]
    return list(zip(*groups))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def payload(path, obj):
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode("utf-8")
    # GzipFile fixes the timestamp and omits the platform-specific OS marker.
    import io
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0, compresslevel=6) as out:
        out.write(raw)
    path.write_bytes(buf.getvalue())
    return sha(buf.getvalue())


def slug(task):
    return task.replace("/","-")


def raw(root, path, index):
    data = (root/path).read_bytes()
    git_sha = hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
    if git_sha != index["blobs"][path]:
        raise ValueError(f"upstream Git blob mismatch: {path}")
    return data


def decode_groups(files, sample):
    if sample:
        pairs = sorted((p,p[:-10]+"_output.txt") for p in files if p.endswith("_input.txt"))
    else:
        pairs = sorted((p,p[:-3]+".ans") for p in files if p.endswith(".in"))
    if not pairs:
        raise ValueError("no official groups")
    groups = []
    for inp,out in pairs:
        text, answer = files[inp], files[out]
        n = int(text.split(None,1)[0])
        lines = [line.strip() for line in answer.splitlines() if line.strip()]
        if n <= 0 or n != len(lines):
            raise ValueError(f"input/output case count mismatch: {inp}")
        for i,line in enumerate(lines,1):
            m = re.fullmatch(rf"Case #{i}: (.+)",line)
            if not m or not re.fullmatch(r"-?\d+|IMPOSSIBLE|CRIME TIME|Infinity",m[1]):
                raise ValueError(f"unsupported answer shape: {out} case {i}")
        groups.append(dict(input_file=inp,answer_file=out,input=text,answer=answer,cases=n))
    return groups


def build(source, dest):
    index = json.loads(INDEX.read_text())
    for d in ["public","evaluator"]:
        (dest/d).mkdir(parents=True,exist_ok=True)
    (dest/"LICENSE.upstream").write_bytes(raw(source,"LICENSE",index))
    cases, batches = {},{}
    for j,row in enumerate(selected(index),1):
        batch=f"G{j:02d}"
        batches[batch]=list(map(slug,row))
        for task in row:
            prefix = "codejam/"+task+"/"
            files = {p[len(prefix):]:raw(source,p,index).decode("utf-8") for p in index["blobs"] if p.startswith(prefix)}
            sample = decode_groups({k:v for k,v in files.items() if "/problem_statement/" in "/"+k}, True)
            secret = decode_groups({k:v for k,v in files.items() if k.startswith("data/secret/")}, False)
            key=slug(task)
            public=dict(statement=files["problem_statement/problem.html"],sample=sample,
                        upstream_problem_yaml=files["problem.yaml"],source_path=prefix)
            public_sha=payload(dest/"public"/(key+".json.gz"),public)
            secret_sha=payload(dest/"evaluator"/(key+".json.gz"),secret)
            cases[key]=dict(source_path=prefix,year=int(task[:4]),round=task.split("/")[1],batch=batch,
                            public_sha256=public_sha,evaluator_sha256=secret_sha,sample_groups=len(sample),
                            sample_cases=sum(g["cases"] for g in sample),secret_groups=len(secret),
                            secret_cases=sum(g["cases"] for g in secret))
    hashes={n:sha((ROOT/n).read_bytes()) for n in ["bench.py","build.py","frame.txt","source-index.json"]}
    manifest=dict(schema_version=1,revision=index["revision"],source=index["source"],batches=batches,
                  tasks=cases,files_sha256=hashes,timeout_seconds_per_group=45,
                  grade_rule="pass every official secret group; public samples reported separately")
    (dest/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    build(args.source,args.destination)
