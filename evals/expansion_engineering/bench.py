"""Offline benchmark preparation, grading, sealing and author preflight."""
import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FROZEN = ROOT / "manifest.json"
TASKS = ROOT / "tasks"
BATCHES = {
    "A": ["journal-replay", "paired-outcomes", "capped-allocation"],
    "B": ["lease-fencing", "dag-dispatch", "pooled-covariance"],
    "C": ["budget-reservations", "artifact-publication", "span-attribution"],
    "D": ["json-frames", "watermark-windows", "layered-profiles"],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def files(root):
    return sorted(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def frozen_state():
    sources = [ROOT / f for f in ("bench.py", "runner.py", "frame.txt")] + files(TASKS)
    hashes = {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sources}
    cases = {}
    for task in sorted(TASKS.iterdir()):
        if not task.is_dir():
            continue
        tree = ast.parse((task / "checks.py").read_text())
        tests = sorted(x.name for cls in tree.body if isinstance(cls, ast.ClassDef)
                       for x in cls.body if isinstance(x, ast.FunctionDef) and x.name.startswith("test_"))
        if not tests or len(set(tests)) != len(tests):
            raise ValueError(f"missing or duplicate test names in {task}")
        cases[task.name] = dict(tests=tests, issue_sha256=hashes[f"tasks/{task.name}/issue.md"])
    if sorted(x for group in BATCHES.values() for x in group) != sorted(cases):
        raise ValueError("batches do not partition cases")
    return dict(schema_version=1, suite="expansion_engineering",
                provenance="Constructed offline research-harness components authored for this comparison.",
                task_unit="one independent issue", pass_rule="all frozen acceptance checks pass",
                batch_size=3, batches=BATCHES, tasks=cases, sha256=hashes)


def verify():
    expected = json.loads(FROZEN.read_text())
    if expected != frozen_state():
        raise ValueError("frozen manifest mismatch")
    return expected


def task_dir(t):
    if t not in {x for group in BATCHES.values() for x in group}:
        raise ValueError(f"unknown task {t}")
    return TASKS / t


def prepare(task, out):
    src = task_dir(task)
    shutil.copytree(src / "start", out, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(src / "issue.md", out / "ISSUE.md")


def candidate_files(work):
    if not work.is_dir():
        raise ValueError(f"missing workspace {work}")
    collected = []
    for path in sorted(work.rglob("*")):
        if any(part.startswith(".") or part == "__pycache__" for part in path.relative_to(work).parts):
            continue
        if path.is_symlink():
            raise ValueError("candidate symlinks are unsupported")
        if path.is_file() and path.name != "ISSUE.md":
            collected.append(path)
    return collected


def grade(task, work, manifest):
    case = task_dir(task)
    names = manifest["tasks"][task]["tests"]
    out = dict(task=task, accepted=False, tests_total=len(names), tests_passed=0,
               passed=[], failed_or_unexecuted=names, problems=[])
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp)
        code = fresh / "candidate"
        code.mkdir()
        for p in candidate_files(work):
            target = code / p.relative_to(work)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, target)
        checks = fresh / "checks.py"
        shutil.copyfile(case / "checks.py", checks)
        try:
            p = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "runner.py"), str(code), str(checks)],
                               cwd=code, capture_output=True, text=True, timeout=15)
        except subprocess.TimeoutExpired:
            out["problems"] = ["acceptance process timed out at 15 seconds"]
            return out
        if p.returncode:
            out["problems"] = [p.stderr[-4000:] or f"runner exited {p.returncode}"]
            return out
        try:
            report = json.loads(p.stdout.splitlines()[-1])
        except (IndexError, ValueError):
            out["problems"] = ["missing structured acceptance result", p.stdout[-1000:]]
            return out
        passed = sorted(set(report["passed"]) & set(names))
        out.update(passed=passed, tests_passed=len(passed), failed_or_unexecuted=sorted(set(names)-set(passed)),
                   problems=report["problems"], accepted=passed == names and report["run"] == len(names)
                   and not report["problems"] and not report["skipped"])
    return out


def seal(work, archive):
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for p in candidate_files(work):
            entry = zipfile.ZipInfo(p.relative_to(work).as_posix(), (2000, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, p.read_bytes())
    return dict(file=str(archive), sha256=sha(archive.read_bytes()))


def preflight(manifest):
    result = {}
    for task in manifest["tasks"]:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "workspace"
            prepare(task, work)
            base = grade(task, work, manifest)
            shutil.copytree(task_dir(task)/"reference", work, dirs_exist_ok=True)
            fix = grade(task, work, manifest)
            result[task] = dict(tests=base["tests_total"], base_passed=base["tests_passed"],
                                base_failed=base["failed_or_unexecuted"], reference_passed=fix["tests_passed"],
                                reference_ok=fix["accepted"])
            if not fix["accepted"]:
                result[task]["reference_diagnostics"] = fix["problems"]
    return dict(manifest_sha256=sha(FROZEN.read_bytes()), tasks=len(result),
                acceptance_checks=sum(r["tests"] for r in result.values()),
                verified=all(r["base_failed"] and r["reference_ok"] for r in result.values()), cases=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    for name in ["freeze","verify","preflight"]:
        subs.add_parser(name)
    for name in ["prepare","grade","prepare-batch","grade-batch"]:
        command = subs.add_parser(name)
        command.add_argument("name")
        command.add_argument("work", type=Path)
    command = subs.add_parser("seal")
    command.add_argument("work", type=Path)
    command.add_argument("archive", type=Path)
    args = parser.parse_args()
    if args.cmd == "freeze":
        with FROZEN.open("x") as f:
            f.write(json.dumps(frozen_state(), indent=2, sort_keys=True)+"\n")
        return
    manifest = verify()
    if args.cmd == "verify":
        record = dict(verified=True, manifest_sha256=sha(FROZEN.read_bytes()), tasks=len(manifest["tasks"]))
    elif args.cmd == "preflight":
        record = preflight(manifest)
    elif args.cmd == "seal":
        record = seal(args.work, args.archive)
    elif args.cmd == "prepare":
        prepare(args.name,args.work)
        record = dict(workspace=str(args.work), task=args.name, issue_sha256=manifest["tasks"][args.name]["issue_sha256"])
    elif args.cmd == "grade":
        record = grade(args.name,args.work,manifest)
    elif args.cmd == "prepare-batch":
        ids = BATCHES[args.name]
        args.work.mkdir(parents=True,exist_ok=False)
        for task in ids:
            prepare(task,args.work/task)
        shutil.copyfile(ROOT/"frame.txt",args.work/"INSTRUCTIONS.txt")
        record = dict(batch=args.name,tasks=ids,workspace=str(args.work))
    else:
        record = {t:grade(t,args.work/t,manifest) for t in BATCHES[args.name]}
    print(json.dumps(record,indent=2,sort_keys=True))
    if args.cmd == "preflight" and not record["verified"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
