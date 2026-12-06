"""Archive immutable session evidence and an explicitly timed progress snapshot."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


def copy_once(source, target):
    if target.exists():
        if target.read_bytes() != source.read_bytes():
            raise ValueError(f"archived evidence changed: {target}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--runner", type=Path, help="the exact runner used by this protocol; known frozen runners are detected by default")
    a = p.parse_args()
    if a.runner is None:
        frozen = json.loads((a.run / "plan.json").read_text())["implementation_sha256"]
        name = "calibration_session.py" if "evals/expansion/calibration_session.py" in frozen else "session.py"
        a.runner = Path(__file__).with_name(name)
    for name in ["plan.json", "plan.sha256", "questions.jsonl"]:
        source = a.run / name
        if source.exists():
            copy_once(source, a.destination / name)
    sealed = []
    for record in sorted((a.run / "records").glob("*")):
        if not (record / "seal.json").exists() and not (record / "empty.json").exists():
            continue
        sealed.append(record.name)
        for source in sorted(record.rglob("*")):
            if source.is_file() and "candidate-source" not in source.parts:
                copy_once(source, a.destination / "records" / source.relative_to(a.run / "records"))
    for source in sorted((a.run / "grades").glob("*.json")):
        copy_once(source, a.destination / "grades" / source.name)
    snapshot = a.destination / "snapshots" / a.snapshot
    if snapshot.exists():
        raise ValueError("snapshot already exists")
    result = subprocess.run(
        [sys.executable, "-B", str(a.runner),
         "summarize", str(a.run), "--export", str(snapshot), "--traces"],
        check=True, capture_output=True, text=True)
    summary = json.loads(result.stdout)
    index = {"archived_at": datetime.now(timezone.utc).isoformat(),
             "source_run": str(a.run), "sealed_or_empty_packets": sealed,
             "provider_tokens": None,
             "files": {str(f.relative_to(a.destination)): hashlib.sha256(f.read_bytes()).hexdigest()
                       for f in sorted(a.destination.rglob("*")) if f.is_file()}}
    (snapshot / "archive.json").write_text(json.dumps(index, indent=2) + "\n")
    print(json.dumps({"archive": str(a.destination), "snapshot": a.snapshot,
                      "sealed_or_empty_packets": len(sealed),
                      "host_invocations_started": summary["host_invocations_started"]}))


if __name__ == "__main__":
    main()
