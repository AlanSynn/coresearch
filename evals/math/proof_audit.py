"""Audit a sealed submission as evidence without inventing a new owner invocation.

    python evals/math/proof_audit.py prepare RUN ITEM AUDIT
    python evals/math/proof_audit.py submit AUDIT HOST_RECEIPT.json
    python evals/math/proof_audit.py status AUDIT

Dispatch the exact prompt in each printed packet. The stored source and prior
run are never edited. Only new reviewer and conditional owner calls count here.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import engine, prompts


VERSIONS = ("v1", "v2")


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def immutable(path, value):
    """Publish one complete JSON record. A repeated identical write is safe."""
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
            try:
                os.link(temporary, path)
            except FileExistsError:
                if path.read_bytes() != data:
                    raise ValueError(f"conflicting immutable record: {path.name}")
        finally:
            temporary.unlink(missing_ok=True)


def source_record(directory, item):
    dbfile = (directory / "run.sqlite3").resolve(strict=True)
    with closing(sqlite3.connect(dbfile.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("""SELECT r.*, i.question FROM request r JOIN item i ON i.id=r.item
                            WHERE i.id=? AND i.state='complete' AND r.seq=0
                              AND r.role IN ('direct','owner') AND r.state='completed'""", (item,)).fetchone()
        if row is None:
            raise ValueError("a sealed, completed item with an original owner submission is required")
        domain = json.loads(db.execute("SELECT config FROM run WHERE id=1").fetchone()[0])["domain"]
        reply = json.loads(row["response"])
        engine.validate_response(reply, row)
        if row["digest"] != digest(row["prompt"]) or reply.get("request_id") != row["id"]:
            raise ValueError("sealed source request, rendered prompt and receipt do not agree")
        source_ref = reply.get("source_ref")
        if not source_ref:
            source_ref = f"{reply['thread_id']}/{reply['turn_id']}"
        return {
            "item_id": item, "role": row["role"], "domain": domain, "request_id": row["id"],
            "model": row["model"], "effort": row["effort"], "transport": reply["transport"],
            "source_ref": source_ref, "route_evidence": reply["route_evidence"],
            "prompt_sha256": row["digest"], "question_sha256": digest(row["question"]),
            "answer_sha256": digest(reply["text"]), "receipt_sha256": digest(engine.encoded(reply)),
            "question": row["question"], "text": reply["text"],
        }


def make_packet(manifest, policy, role, driver_reply=None):
    src = manifest["source"]
    if role == "driver":
        prompt = prompts.driver(src["question"], src["domain"], src["text"], policy)
        model, effort = manifest["driver"], manifest["driver_effort"]
        parent_receipt = src["receipt_sha256"]
    else:
        prompt = prompts.revisit(src["question"], src["domain"], src["text"], driver_reply["text"])
        model, effort = src["model"], src["effort"]
        parent_receipt = digest(engine.encoded(driver_reply))
    sha = digest(prompt)
    key = digest(engine.encoded([src["request_id"], parent_receipt, policy, role, model, effort, sha]))
    return {"id": key, "kind": "retrospective-proof-audit", "role": role, "sequence": 1 if role == "driver" else 2,
            "item_id": src["item_id"], "policy": policy, "model": model, "effort": effort,
            "prompt": prompt, "prompt_sha256": sha, "source_request_id": src["request_id"],
            "parent_receipt_sha256": parent_receipt}


def prepare(run, item, directory, driver="gpt-6.2-sol", effort="max"):
    engine.config(driver=driver, driver_effort=effort)
    source = source_record(run, item)
    manifest = {"kind": "retrospective-proof-audit", "source": source, "driver": driver,
                "driver_effort": effort, "policies": list(VERSIONS), "max_new_calls": 4}
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    name = directory / "audit.json"
    if not name.exists() and any(directory.iterdir()):
        raise ValueError("choose a new audit directory")
    immutable(name, manifest)
    packets = []
    for policy in VERSIONS:
        path = directory / f"{policy}-driver.request.json"
        immutable(path, make_packet(manifest, policy, "driver"))
        packets.append(str(path))
    return {"source_request_id": source["request_id"], "source_answer_sha256": source["answer_sha256"],
            "packets": packets}


def submit(directory, receipt):
    with (directory / ".receipt.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return record_receipt(directory, receipt)


def record_receipt(directory, receipt):
    manifest = read(directory / "audit.json")
    if not isinstance(receipt, dict) or receipt.get("transport") != "session-hosted":
        raise ValueError("this retrospective bridge accepts a declared session-hosted receipt")
    if not isinstance(receipt.get("source_ref"), str) or not receipt["source_ref"].strip():
        raise ValueError("the session-hosted receipt needs a unique invocation reference")
    src = manifest["source"]
    if digest(src["text"]) != src["answer_sha256"] or digest(src["question"]) != src["question_sha256"]:
        raise ValueError("stored source content disagrees with its registered fingerprint")
    for policy in VERSIONS:
        for role in ("driver", "revisit"):
            stem = f"{policy}-{role}"
            request_path = directory / (stem + ".request.json")
            if not request_path.is_file():
                continue
            request = read(request_path)
            if request["id"] != receipt.get("request_id"):
                continue
            if digest(request["prompt"]) != request["prompt_sha256"] or request["prompt_sha256"] != receipt.get("prompt_sha256"):
                raise ValueError("audit receipt must include the exact prompt_sha256")
            engine.validate_response(receipt, {**request, "digest": request["prompt_sha256"]})
            if receipt["source_ref"] == manifest["source"]["source_ref"]:
                raise ValueError("the historical source is evidence, not a new call")
            for other_path in directory.glob("*.receipt.json"):
                if other_path.name != stem + ".receipt.json" and read(other_path)["source_ref"] == receipt["source_ref"]:
                    raise ValueError("one hosted invocation cannot be recorded as two audit calls")
            immutable(directory / (stem + ".receipt.json"), receipt)
            followup = None
            if role == "driver" and prompts.driver_action(receipt["text"]) == "PROBE":
                path = directory / f"{policy}-revisit.request.json"
                immutable(path, make_packet(manifest, policy, "revisit", receipt))
                followup = str(path)
            return {"policy": policy, "role": role, "followup_packet": followup}
    raise ValueError("unknown audit request_id")


def status(directory):
    manifest = read(directory / "audit.json")
    complete, branches = [], {}
    for policy in VERSIONS:
        branch = {}
        for role in ("driver", "revisit"):
            stem = f"{policy}-{role}"
            if not (directory / (stem + ".request.json")).is_file():
                continue
            receipt_file = directory / (stem + ".receipt.json")
            if not receipt_file.is_file():
                branch[role] = {"state": "awaiting_receipt"}
                continue
            receipt = read(receipt_file)
            complete.append(receipt["source_ref"])
            branch[role] = {"state": "completed", "source_ref": receipt["source_ref"],
                            "wall_seconds": receipt.get("wall_seconds"), "usage": receipt.get("usage")}
            if role == "driver":
                branch[role]["action"] = prompts.driver_action(receipt["text"])
            else:
                branch[role]["submitted_answer"] = prompts.final_line(receipt["text"])
        branches[policy] = branch
    return {"kind": manifest["kind"], "item_id": manifest["source"]["item_id"],
            "source_request_id": manifest["source"]["request_id"], "counted_source_calls": 0,
            "new_calls_with_receipts": len(set(complete)), "branches": branches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("prepare")
    start.add_argument("run", type=Path)
    start.add_argument("item")
    start.add_argument("directory", type=Path)
    start.add_argument("--driver", default="gpt-6.2-sol")
    start.add_argument("--effort", default="max")
    add = commands.add_parser("submit")
    add.add_argument("directory", type=Path)
    add.add_argument("receipt", type=Path)
    commands.add_parser("status").add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            result = prepare(args.run, args.item, args.directory, args.driver, args.effort)
        elif args.command == "submit":
            result = submit(args.directory, read(args.receipt))
        else:
            result = status(args.directory)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, sqlite3.Error) as error:
        print(f"proof_audit: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
