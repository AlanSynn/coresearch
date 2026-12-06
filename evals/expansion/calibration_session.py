# Separately versioned ordinary-Sol calibration; frozen primary session.py is unchanged.
"""Run paired, batch-hosted evaluations against the real core v3 mailbox."""
import argparse
from collections import Counter
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from core import engine


ROLES = {"direct": 0, "owner": 0, "driver": 1, "revisit": 2}
OWNER = "gpt-6.2-sol"
DRIVER = "gpt-6.2-sol"
VALID_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\Z")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def read(path):
    return json.loads(path.read_bytes())


def write_once(path, data):
    """Publish complete bytes or verify an identical previous write."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        try:
            os.link(temporary, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError(f"conflicting immutable file: {path}")
    finally:
        temporary.unlink()


def save(path, value):
    write_once(path, json_bytes(value))


def utc(value=None):
    at = datetime.now(timezone.utc) if value is None else datetime.fromisoformat(value.replace("Z", "+00:00"))
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("timestamps require an explicit timezone")
    return at.astimezone(timezone.utc)


def stamp(at):
    return at.isoformat(timespec="microseconds")


def sources():
    paths = [Path(__file__).resolve(), ROOT / "core/engine.py", ROOT / "core/prompts.py"]
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in paths}


@contextmanager
def locked(run):
    with (run / ".operator.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def prepare_questions(data):
    rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    seen = set()
    allowed = {"id", "question", "direct_question", "core_question", "metadata", "workspace", "workspaces"}
    if not rows:
        raise ValueError("empty question set")
    for row in rows:
        if not isinstance(row, dict) or set(row) - allowed:
            raise ValueError("question rows accept id, question, arm overrides and private metadata/workspaces")
        item = row.get("id")
        if not isinstance(item, str) or not VALID_ID.fullmatch(item) or item in seen:
            raise ValueError(f"invalid or duplicate item ID: {item!r}")
        seen.add(item)
        for arm in ("direct", "core"):
            question = row.get(arm + "_question", row.get("question"))
            if not isinstance(question, str) or not question.strip():
                raise ValueError(f"missing {arm} question for {item}")
    return rows


def freeze(args):
    if not args.direct_only:
        raise ValueError("calibration runner admits only the registered direct-only Sol-low arm")
    run = args.run.resolve()
    if run.exists():
        raise ValueError(f"run already exists: {run}")
    if args.batch_size < 1 or args.soft_seconds < 1:
        raise ValueError("batch size and cumulative soft seconds must be positive")
    data = args.questions.read_bytes()
    rows = prepare_questions(data)
    by_id = {r["id"]: r for r in rows}
    commitment = set(args.commitment_ids.split(",")) if args.commitment_ids else set()
    if commitment - set(by_id) or (commitment and args.direct_only):
        raise ValueError("commitment IDs must belong to a paired run")
    order = sorted(by_id, key=lambda i: digest((args.seed + "\0item\0" + i).encode()))
    first = int(digest((args.seed + "\0arm").encode())[:2], 16) % 2
    blocks = []
    for n, offset in enumerate(range(0, len(order), args.batch_size)):
        arms = ["direct", "owner"] if (n + first) % 2 == 0 else ["owner", "direct"]
        blocks.append({"id": f"b{n + 1:02}", "items": order[offset:offset + args.batch_size],
                       "initial_order": ["direct"] if args.direct_only else arms})
    groups = {"direct": order}
    if not args.direct_only:
        groups.update({"adaptive": [i for i in order if i not in commitment],
                       "commitment": [i for i in order if i in commitment]})
    items = {}
    for i in order:
        row = by_id[i]
        direct = row.get("direct_question", row.get("question"))
        research = row.get("core_question", row.get("question"))
        items[i] = {"review": "commitment" if i in commitment else "adaptive",
                    "direct_question_sha256": digest(direct.encode()),
                    "core_question_sha256": digest(research.encode()),
                    **{k: row[k] for k in ("metadata", "workspace", "workspaces") if k in row}}
    run.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=run.parent, prefix=".freeze-") as tmp:
        staging = Path(tmp) / "run"
        staging.mkdir(mode=0o700)
        configs = {}
        for group, ids in groups.items():
            if not ids:
                continue
            is_direct = group == "direct"
            cfg = engine.config(mode="direct" if is_direct else "research", domain=args.domain,
                                owner=OWNER, driver=DRIVER, effort="low", policy="v3",
                                review="commitment" if group == "commitment" else "adaptive",
                                max_probes=0 if is_direct else 1, max_calls=len(ids) * (1 if is_direct else 3))
            field = "direct_question" if is_direct else "core_question"
            qs = [{"id": i, "question": by_id[i].get(field, by_id[i].get("question"))} for i in ids]
            engine.initialize(staging / "ledgers" / group, qs, cfg)
            configs[group] = cfg
        plan = {"schema": 1, "frozen_at": stamp(utc()), "seed": args.seed, "domain": args.domain,
                "batch_size": args.batch_size, "soft_seconds_per_block_arm": args.soft_seconds,
                "execution": "fresh session-hosted context per nonempty block/arm/role packet",
                "direct_only": args.direct_only, "provider_tokens": None, "backend_round_trips": None,
                "question_file_sha256": digest(data), "implementation_sha256": sources(),
                "configs": configs, "items": items, "blocks": blocks}
        write_once(staging / "questions.jsonl", data)
        save(staging / "plan.json", plan)
        write_once(staging / "plan.sha256", (digest(json_bytes(plan)) + "\n").encode())
        staging.rename(run)
    return {"run": str(run), "plan_sha256": digest(json_bytes(plan)), "items": len(order), "blocks": blocks}


def plan_for(run):
    data = (run / "plan.json").read_bytes()
    if digest(data) != (run / "plan.sha256").read_text().strip():
        raise ValueError("frozen plan digest differs")
    return json.loads(data)


def locate(plan, name):
    try:
        block_name, role = name.split("-")
        block = next(b for b in plan["blocks"] if b["id"] == block_name)
    except (ValueError, StopIteration):
        raise ValueError("use a frozen packet name such as b01-direct or b01-owner") from None
    if role not in ROLES or (plan["direct_only"] and role != "direct"):
        raise ValueError(f"role not in this plan: {role}")
    return block, role


def group_for(plan, item, role):
    return "direct" if role == "direct" else plan["items"][item]["review"]


def prior_roles(role):
    return {"direct": [], "owner": [], "driver": ["owner"], "revisit": ["owner", "driver"]}[role]


def balance(run, plan, block, role):
    spent = 0.0
    for prior in prior_roles(role):
        zero = run / "records" / (block["id"] + "-" + prior) / "empty.json"
        sealed = run / "records" / (block["id"] + "-" + prior) / "seal.json"
        if zero.exists():
            continue
        if not sealed.exists():
            raise ValueError(f"finish {block['id']}-{prior} first")
        elapsed = read(sealed)["observed_occupancy_seconds"]
        if elapsed is None:
            return None
        spent += elapsed
    return max(0.0, plan["soft_seconds_per_block_arm"] - spent)


def assignment(packet, output, seconds):
    return (f"Read only the assigned task packet at {packet}. It is a UTF-8 JSON array with "
            "one id and verbatim prompt per item. Work in the listed order. Follow each prompt "
            "separately using only authorized sources, the assigned workspace when supplied, "
            "and offline computation. Do not access other packets, graders, solutions or agents. "
            f"The batch shares a soft working allowance of {seconds:.3f} seconds. "
            f"Write each complete unedited public response as UTF-8 text to {output}/<id>.txt "
            "as soon as ready, including any requested reasoning and exact protocol lines. "
            "Write to a temporary sibling and rename it to <id>.txt in one operation. "
            "Apply requested workspace edits in the assigned workspace. Return a short delivery "
            "note when finished. A missing response file is recorded as missing.")


def stage(args, plan):
    run, name = args.run, args.batch
    block, role = locate(plan, name)
    record = run / "records" / name
    meta = record / "packet.json"
    if meta.exists():
        p = read(meta)
        return {"batch": name, "request_count": len(p["requests"]), "model": p["model"], "effort": "low",
                "assignment": p["assignment"], "assignment_file": str(record / "assignment.txt"),
                "already_sealed": (record / "seal.json").exists()}
    if (record / "empty.json").exists():
        return read(record / "empty.json")
    left = balance(run, plan, block, role)
    reason = "remaining_time_unknown" if left is None else "shared_time_exhausted" if left <= 0 else None
    requests = []
    if reason is None:
        for item in block["items"]:
            group = group_for(plan, item, role)
            with closing(engine.connect(run / "ledgers" / group)) as db:
                row = db.execute("SELECT * FROM request WHERE item=? AND role=? AND seq=?",
                                 (item, role, ROLES[role])).fetchone()
                if row is None:
                    continue
                if row["state"] == "ready":
                    envelope = engine.claim(db, item=item, role=role, expected_id=row["id"])
                elif row["state"] == "dispatched":
                    envelope = engine.envelope(row)  # recover a claim made before packet publication
                else:
                    raise ValueError(f"unexpected request state for {name}/{item}: {row['state']}")
                if envelope is None:
                    raise ValueError(f"core declined a frozen request for {name}/{item}")
                requests.append({**envelope, "group": group})
    if not requests:
        empty = {"batch": name, "request_count": 0, "reason": reason or "no_core_request",
                 "remaining_seconds": left}
        save(record / "empty.json", empty)
        return empty
    opaque = digest((plan["seed"] + "\0packet\0" + name).encode())[:20]
    box = run / "packets" / opaque
    output = box / "answers"
    output.mkdir(parents=True, exist_ok=True)
    payload = json_bytes([{"id": r["item_id"], "prompt": r["prompt"]} for r in requests])
    packet = box / "tasks.json"
    write_once(packet, payload)
    message = assignment(packet, output, left)
    write_once(record / "assignment.txt", message.encode())
    save(meta, {"batch": name, "block": block["id"], "role": role, "requests": requests,
                "model": requests[0]["model"], "effort": "low", "assignment": message,
                "assignment_sha256": digest(message.encode()), "packet_sha256": digest(payload),
                "packet_file": str(packet), "response_dir": str(output), "shared_seconds_available": left})
    return {"batch": name, "request_count": len(requests), "model": requests[0]["model"],
            "effort": "low", "assignment": message, "assignment_file": str(record / "assignment.txt")}


def start(args, plan):
    run, name = args.run, args.batch
    locate(plan, name)
    record = run / "records" / name
    packet = read(record / "packet.json")
    if (args.model, args.effort) != (packet["model"], packet["effort"]):
        raise ValueError("host-assigned route differs from the frozen core route")
    if not args.source.strip():
        raise ValueError("provide the unique host task or turn reference")
    message = args.assignment_file.read_bytes() if args.assignment_file else packet["assignment"].encode()
    data = {"source_ref": args.source, "model": args.model, "effort": args.effort,
            "route_evidence": args.route_evidence, "launch_message_sha256": digest(message)}
    existing = record / "start.json"
    if existing.exists():
        previous = read(existing)
        if any(previous[k] != v for k, v in data.items()) or (args.at and utc(args.at) != utc(previous["at"])):
            raise ValueError("conflicting dispatch marker")
        return previous
    if any(read(p)["source_ref"] == args.source for p in (run / "records").glob("*/start.json")):
        raise ValueError("a fresh packet requires a distinct host task or turn reference")
    if digest(Path(packet["packet_file"]).read_bytes()) != packet["packet_sha256"]:
        raise ValueError("solver packet digest differs")
    if any(Path(packet["response_dir"]).glob("*.txt")) and not args.at:
        raise ValueError("answers already present; supply an actual recorded dispatch time with --at")
    at = utc(args.at)
    if at > utc():
        raise ValueError("dispatch time is in the future")
    data.update(at=stamp(at), deadline_at=stamp(at + timedelta(seconds=packet["shared_seconds_available"])),
                basis="operator-supplied host timestamp" if args.at else "operator pre-dispatch clock marker")
    write_once(record / "launch-message.txt", message)
    save(existing, data)
    return data


def attached_files(values, ids):
    result = {i: [] for i in ids}
    for value in values:
        item, sep, filename = value.partition("=")
        if not sep or item not in result:
            raise ValueError("--artifact requires an assigned ID=FILE")
        source = Path(filename).resolve(strict=True)
        if not source.is_file() or any(p.name == source.name for p in result[item]):
            raise ValueError("artifacts for an item must be files with distinct names")
        result[item].append(source)
    return result


def snapshot(args, record, packet, marker):
    name = packet["batch"]
    at = utc(marker["at"])
    end = utc(args.finished_at)
    if end < at or end > utc():
        raise ValueError("end time must follow dispatch and cannot be in the future")
    deadline = utc(marker["deadline_at"])
    wall = (end - at).total_seconds()
    output = args.responses or Path(packet["response_dir"])
    ids = [r["item_id"] for r in packet["requests"]]
    supplied = attached_files(args.artifact, ids)
    if args.outcome == "returned" and not args.missing_reason:
        missing = [i for i in ids if not (output / (i + ".txt")).is_file()]
        if missing:
            raise ValueError(f"missing answers {missing}; pass --missing-reason if the host turn ended")
    # All files and their metadata become visible in one rename, before modifying any core ledger.
    with tempfile.TemporaryDirectory(dir=record, prefix=".seal-") as tmp:
        frozen = Path(tmp) / "observations"
        frozen.mkdir()
        observations = {}
        for i in ids:
            path = output / (i + ".txt")
            artifacts = []
            for source in supplied[i]:
                data = source.read_bytes()
                rel = f"artifacts/{i}/{source.name}"
                write_once(frozen / rel, data)
                artifacts.append({"file": rel, "bytes": len(data), "sha256": digest(data),
                                  "source_mtime_ns": source.stat().st_mtime_ns,
                                  "cutoff_basis": "operator-supplied file; replay/cutoff evidence external"})
            observation = {"response_file": None, "response_sha256": None, "artifacts": artifacts}
            reason = args.missing_reason or ("solver_deadline" if args.outcome == "interrupted" else "missing_response")
            if path.is_file():
                stat = path.stat()
                data = path.read_bytes()
                if path.stat().st_mtime_ns != stat.st_mtime_ns or len(data) != stat.st_size:
                    raise ValueError(f"response changed during capture: {i}")
                rel = f"answers/{i}.txt"
                write_once(frozen / rel, data)
                observation.update(response_file=rel, response_sha256=digest(data),
                                   response_bytes=len(data), response_mtime_ns=stat.st_mtime_ns)
                try:
                    content = data.decode("utf-8")
                    reason = None if content.strip() else "empty_response"
                except UnicodeDecodeError:
                    reason = "invalid_response_utf8"
                # The worker is instructed to atomically rename a finished response file.
                # A response arriving after the cutoff stays in the archive but cannot advance core.
                if stat.st_mtime_ns < int(at.timestamp() * 1e9):
                    reason = "predates_dispatch"
                elif stat.st_mtime_ns > int(deadline.timestamp() * 1e9):
                    reason = "solver_deadline"
                elif stat.st_mtime_ns > int(end.timestamp() * 1e9):
                    reason = "post_observation_response"
            if args.outcome == "unknown":
                reason = "host_effect_unknown"
            observation["reason"] = reason
            observations[i] = observation
        note = None
        if args.delivery_note:
            content = args.delivery_note.read_bytes()
            write_once(frozen / "delivery-note.txt", content)
            note = digest(content)
        evidence = {"batch": name, "source_ref": marker["source_ref"], "model": marker["model"],
                    "effort": marker["effort"], "outcome": args.outcome,
                    "started_at": marker["at"], "finished_at": stamp(end), "deadline_at": marker["deadline_at"],
                    "end_basis": "operator-supplied host timestamp" if args.finished_at else "operator seal clock marker",
                    "observed_occupancy_seconds": wall if args.outcome != "unknown" else None,
                    "observed_elapsed_seconds": wall, "assignment_sha256": marker["launch_message_sha256"],
                    "packet_sha256": packet["packet_sha256"], "delivery_note_sha256": note,
                    "provider_tokens": None, "backend_round_trips": None, "items": observations}
        save(frozen / "seal.json", evidence)
        frozen.rename(record / "observations")
    return evidence


def seal(args, plan):
    run, name = args.run, args.batch
    locate(plan, name)
    record = run / "records" / name
    packet, marker = read(record / "packet.json"), read(record / "start.json")
    observed = record / "observations"
    if observed.exists():
        evidence = read(observed / "seal.json")
    else:
        evidence = snapshot(args, record, packet, marker)
    states = Counter()
    for r in packet["requests"]:
        item, rid = r["item_id"], r["id"]
        obs = evidence["items"][item]
        with closing(engine.connect(run / "ledgers" / r["group"])) as db:
            if obs["reason"] is None:
                data = (observed / obs["response_file"]).read_bytes()
                if digest(data) != obs["response_sha256"]:
                    raise ValueError(f"archived response digest differs: {item}")
                response = {"request_id": rid, "text": data.decode(), "model": marker["model"],
                            "effort": marker["effort"], "transport": "session-hosted",
                            "source_ref": marker["source_ref"], "route_evidence": marker["route_evidence"],
                            "prompt_sha256": r["prompt_sha256"], "usage": None, "wall_seconds": None,
                            "backend_model_round_trips": None, "batch_id": name,
                            "batch_packet_sha256": evidence["packet_sha256"],
                            "batch_assignment_sha256": evidence["assignment_sha256"],
                            "response_sha256": obs["response_sha256"]}
                engine.submit(db, response)
                states["submitted"] += 1
            else:
                uncertain = evidence["outcome"] == "unknown"
                state = "uncertain" if uncertain else "failed"
                if engine.get_request(db, rid)["state"] != state:
                    engine.failure(db, rid, obs["reason"], uncertain=uncertain,
                                   observation={"transport": "session-hosted", "host_task": marker["source_ref"],
                                                "end_reason": obs["reason"]})
                states[obs["reason"]] += 1
    # This file is the commit marker. Its presence means every archived item reached engine.submit/failure.
    save(record / "seal.json", evidence)
    return {"batch": name, "outcomes": dict(states), "observed_occupancy_seconds": evidence["observed_occupancy_seconds"],
            "remaining_seconds": None if evidence["observed_occupancy_seconds"] is None
            else max(0.0, packet["shared_seconds_available"] - evidence["observed_occupancy_seconds"])}


def summarize(args, plan):
    run = args.run
    exports = {"direct": [], "core": []}
    statuses = {}
    for group in plan["configs"]:
        with closing(engine.connect(run / "ledgers" / group)) as db:
            rows = engine.results(db, traces=args.traces)
            for row in rows:
                row["review_stratum"] = plan["items"][row["id"]]["review"]
            exports["direct" if group == "direct" else "core"].extend(rows)
            statuses[group] = engine.status(db)
    packets = []
    for block in plan["blocks"]:
        for role in (["direct"] if plan["direct_only"] else ROLES):
            name = block["id"] + "-" + role
            base = run / "records" / name
            empty, start_path, seal_path = (base / (p + ".json") for p in ("empty", "start", "seal"))
            row = {"id": name, "stage": "unreserved", "host_invocations_started": 0}
            if empty.exists():
                row.update(stage="empty", reason=read(empty)["reason"])
            elif (base / "packet.json").exists():
                p = read(base / "packet.json")
                row.update(stage="reserved", logical_requests=len(p["requests"]),
                           available_seconds=p["shared_seconds_available"],
                           packet_sha256=p["packet_sha256"], assignment_sha256=p["assignment_sha256"])
            if start_path.exists():
                m = read(start_path)
                row.update(stage="host_dispatch_marked", source_ref=m["source_ref"], model=m["model"],
                           effort=m["effort"], host_invocations_started=1, started_at=m["at"])
            if seal_path.exists():
                s = read(seal_path)
                row.update(stage="sealed", outcome=s["outcome"], finished_at=s["finished_at"],
                           observed_occupancy_seconds=s["observed_occupancy_seconds"],
                           accepted_item_responses=sum(x["reason"] is None for x in s["items"].values()),
                           item_reasons={i: x["reason"] for i, x in s["items"].items() if x["reason"]})
            packets.append(row)
    by_packet = {p["id"]: p for p in packets}
    block_arms = []
    for block in plan["blocks"]:
        for arm in (["direct"] if plan["direct_only"] else ["direct", "core"]):
            roles = ["direct"] if arm == "direct" else ["owner", "driver", "revisit"]
            seen = [by_packet[block["id"] + "-" + r] for r in roles
                    if by_packet[block["id"] + "-" + r]["host_invocations_started"]]
            elapsed = [p.get("observed_occupancy_seconds") for p in seen]
            wall = sum(elapsed) if all(x is not None for x in elapsed) else None
            # Gaps are outside the soft worker allowance and include queue/controller time.
            gaps = [(utc(b["started_at"]) - utc(a["finished_at"])).total_seconds()
                    for a, b in zip(seen, seen[1:]) if "finished_at" in a]
            block_arms.append({"block": block["id"], "arm": arm, "host_invocations_started": len(seen),
                               "observed_occupancy_seconds": wall, "between_invocation_gap_seconds": sum(gaps),
                               "provider_queue_seconds": None})
    summary = {"planned_items": len(plan["items"]), "planned_blocks": len(plan["blocks"]),
               "planned_initial_arms": len(plan["items"]) * (1 if plan["direct_only"] else 2),
               "plan_sha256": digest((run / "plan.json").read_bytes()),
               "source_hashes_match_current_checkout": plan["implementation_sha256"] == sources(),
               "host_invocations_started": sum(p["host_invocations_started"] for p in packets),
               "core_logical_reservations": sum(s["calls_reserved"] for s in statuses.values()),
               "provider_tokens": None, "backend_round_trips": None, "per_item_worker_seconds": None,
               "worker_occupancy_basis": "operator launch/return markers, including unseparated host overhead",
               "statuses": statuses, "block_arms": block_arms, "packets": packets}
    if args.export:
        args.export.mkdir(parents=True, exist_ok=True)
        order = {i: j for j, i in enumerate(i for b in plan["blocks"] for i in b["items"])}
        for arm, rows in exports.items():
            if rows:
                save(args.export / (arm + ".json"), sorted(rows, key=lambda r: order[r["id"]]))
        save(args.export / "summary.json", summary)
    return summary


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    create = commands.add_parser("freeze", help="preregister a new paired run and initialize its real core ledgers")
    create.add_argument("run", type=Path)
    create.add_argument("--questions", type=Path, required=True, help="UTF-8 JSONL; one id and question per row")
    create.add_argument("--domain", choices=["math", "general"], required=True)
    create.add_argument("--seed", required=True, help="controls paired block order and initial-arm crossover")
    create.add_argument("--batch-size", type=int, required=True)
    create.add_argument("--soft-seconds", type=int, default=960, help="shared across the roles of each block arm")
    create.add_argument("--commitment-ids", default="", help="separate preregistered diagnostic IDs, comma-separated")
    create.add_argument("--direct-only", action="store_true", help="independently labeled follow-up; use a new run")
    for cmd in ("stage", "start", "seal", "summarize"):
        sub = commands.add_parser(cmd)
        sub.add_argument("run", type=Path)
        if cmd != "summarize":
            sub.add_argument("batch", help="for example b01-direct, b01-owner, b01-driver or b01-revisit")
        if cmd == "start":
            sub.add_argument("--source", required=True, help="fresh host-assigned worker task/turn reference")
            sub.add_argument("--model", required=True)
            sub.add_argument("--effort", required=True)
            sub.add_argument("--route-evidence", default="operator attested explicit fresh collaboration model/effort assignment")
            sub.add_argument("--at", help="observed host dispatch UTC timestamp, defaults to the operator clock")
            sub.add_argument("--assignment-file", type=Path, help="actual launch instruction if different from the generated bytes")
        elif cmd == "seal":
            sub.add_argument("--responses", type=Path, help="actual answer directory, defaults to staged answers/")
            sub.add_argument("--outcome", choices=["returned", "interrupted", "failed", "unknown"], default="returned",
                             help="operator's observation of host termination")
            sub.add_argument("--finished-at", help="observed return/cutoff UTC, defaults to operator seal clock")
            sub.add_argument("--missing-reason", help="explicit terminal reason for expected answers that are absent")
            sub.add_argument("--artifact", action="append", default=[], metavar="ID=FILE", help="attach separately sealed workspace artifact")
            sub.add_argument("--delivery-note", type=Path, help="archive the verbatim public host handoff, if available")
        elif cmd == "summarize":
            sub.add_argument("--export", type=Path, help="new immutable snapshot directory with arm exports and summary")
            sub.add_argument("--traces", action="store_true", help="include complete core prompts, raw replies and receipts")
    return p


def main():
    args = parser().parse_args()
    args.run = args.run.resolve()
    try:
        if args.command == "freeze":
            result = freeze(args)
        else:
            with locked(args.run):
                plan = plan_for(args.run)
                result = {"stage": stage, "start": start, "seal": seal, "summarize": summarize}[args.command](args, plan)
        print(json_bytes(result).decode(), end="")
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"session: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
