"""SQLite records the questions, idempotent dispatch receipts and owner decisions."""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from . import prompts


class EpisodeError(ValueError):
    """An invalid request or state transition, suitable for a CLI error."""


SCHEMA = """
CREATE TABLE run (
    id INTEGER PRIMARY KEY CHECK (id=1), config TEXT NOT NULL, state TEXT NOT NULL,
    created TEXT NOT NULL
);
CREATE TABLE item (
    id TEXT PRIMARY KEY, position INTEGER NOT NULL UNIQUE, question TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'active', answer TEXT, final_text TEXT, reason TEXT
);
CREATE TABLE request (
    id TEXT PRIMARY KEY, item TEXT NOT NULL REFERENCES item(id), seq INTEGER NOT NULL,
    role TEXT NOT NULL, model TEXT NOT NULL, effort TEXT NOT NULL, prompt TEXT NOT NULL,
    digest TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'ready', dispatched TEXT,
    receipt TEXT, response TEXT, finished TEXT, UNIQUE(item,seq)
);
CREATE TABLE event (
    seq INTEGER PRIMARY KEY, at TEXT NOT NULL, kind TEXT NOT NULL,
    item TEXT, request TEXT, detail TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def encoded(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def config(*, mode="research", owner="gpt-6.2-astra", driver="gpt-6.2-sol",
           effort="max", driver_effort=None, domain="math", review="adaptive", policy="v1",
           max_probes=1, max_calls=None):
    choices = (("mode", mode, ("direct", "research")), ("domain", domain, ("general", "math")),
               ("review", review, ("adaptive", "commitment")), ("policy", policy, ("v1", "v2", "v3")))
    for name, value, allowed in choices:
        if value not in allowed:
            raise EpisodeError(f"{name} must be one of {', '.join(allowed)}")
    for name in (owner, driver):
        if not isinstance(name, str) or not name.strip() or name.strip().lower() in {"default", "best", "auto"}:
            raise EpisodeError("name the owner and driver models explicitly")
    driver_effort = effort if driver_effort is None else driver_effort
    efforts = {"low", "medium", "high", "xhigh", "max", "ultra"}
    if effort not in efforts or driver_effort not in efforts:
        raise EpisodeError("unsupported reasoning effort")
    if type(max_probes) is not int or max_probes < 0:
        raise EpisodeError("max_probes must be a nonnegative integer")
    if max_calls is not None and (type(max_calls) is not int or max_calls < 1):
        raise EpisodeError("max_calls must be a positive integer")
    return dict(mode=mode, owner=owner, driver=driver, effort=effort, driver_effort=driver_effort,
                domain=domain, review=review, policy=policy, max_probes=max_probes, max_calls=max_calls)


def connect(directory: Path) -> sqlite3.Connection:
    path = directory.resolve() / "run.sqlite3"
    if not path.is_file():
        raise EpisodeError(f"no core run at {directory}")
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=15, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


@contextmanager
def write(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        db.rollback()
        raise
    else:
        db.commit()


def event(db, kind, *, item=None, request=None, detail=None):
    db.execute("INSERT INTO event(at,kind,item,request,detail) VALUES(?,?,?,?,?)",
               (now(), kind, item, request, encoded(detail or {})))


def enqueue(db, item, seq, role, prompt, cfg):
    rid = uuid.uuid4().hex
    model = cfg["driver"] if role == "driver" else cfg["owner"]
    effort = cfg["driver_effort"] if role == "driver" else cfg["effort"]
    digest = hashlib.sha256(prompt.encode()).hexdigest()
    db.execute("""INSERT INTO request(id,item,seq,role,model,effort,prompt,digest)
                  VALUES(?,?,?,?,?,?,?,?)""", (rid, item, seq, role, model, effort, prompt, digest))
    event(db, "requested", item=item, request=rid, detail={"role": role, "prompt_sha256": digest})


def initialize(directory: Path, questions: list[dict], cfg: dict):
    cfg = config(**cfg)
    seen = set()
    for q in questions:
        if not isinstance(q, dict) or set(q) != {"id", "question"}:
            raise EpisodeError("each item must contain exactly id and question; keep grading keys separate")
        if not all(isinstance(v, str) and v.strip() for v in q.values()) or q["id"] in seen:
            raise EpisodeError("item IDs must be unique and the ID and question nonempty strings")
        seen.add(q["id"])
    if not questions:
        raise EpisodeError("a run needs at least one question")
    directory.mkdir(parents=True, exist_ok=False, mode=0o700)
    db = sqlite3.connect(directory / "run.sqlite3", isolation_level=None)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SCHEMA)
        with write(db):
            db.execute("INSERT INTO run VALUES(1,?,'active',?)", (encoded(cfg), now()))
            for index, q in enumerate(questions):
                db.execute("INSERT INTO item(id,position,question) VALUES(?,?,?)",
                           (q["id"], index, q["question"]))
                adaptive = cfg["mode"] == "research" and cfg["max_probes"] > 0
                prompt = prompts.opening(q["question"], cfg["domain"], adaptive, cfg["policy"])
                enqueue(db, q["id"], 0, "owner" if cfg["mode"] == "research" else "direct", prompt, cfg)
    finally:
        db.close()


def envelope(row):
    return {"id": row["id"], "item_id": row["item"], "sequence": row["seq"], "role": row["role"],
            "model": row["model"], "effort": row["effort"], "prompt": row["prompt"],
            "prompt_sha256": row["digest"], "dispatched_at": row["dispatched"]}


def next_ready(db, *, item=None, role=None):
    """Inspect one admissible route without copying its prompt or reserving a slot."""
    run = db.execute("SELECT state,config FROM run").fetchone()
    if run["state"] != "active":
        return None
    limit = json.loads(run["config"])["max_calls"]
    if limit is not None:
        used = db.execute("SELECT count(*) FROM request WHERE dispatched IS NOT NULL").fetchone()[0]
        if used >= limit:
            return None
    return db.execute("""SELECT r.id,r.item,r.seq,r.role,r.model,r.effort
                         FROM request r JOIN item i ON i.id=r.item
                         WHERE r.state='ready' AND i.state='active'
                           AND (? IS NULL OR r.item=?) AND (? IS NULL OR r.role=?)
                         ORDER BY i.position,r.seq LIMIT 1""", (item, item, role, role)).fetchone()


def native_context(db, row):
    """Only a revisit to the same native owner's thread can omit its prior context."""
    if row["role"] != "revisit":
        return {}
    previous = db.execute("SELECT id,response FROM request WHERE item=? AND seq=?",
                          (row["item"], row["seq"] - 2)).fetchone()
    owner = json.loads(previous["response"])
    if owner["transport"] != "codex-app-server":
        return {}
    thread = owner["thread_id"]
    workspace_id = previous["id"]
    ancestors = db.execute("""SELECT id,receipt FROM request WHERE item=? AND seq<?
                              AND role IN ('owner','revisit') ORDER BY seq DESC""",
                           (row["item"], row["seq"] - 2))
    for ancestor in ancestors:
        if json.loads(ancestor["receipt"] or "{}").get("thread_id") != thread:
            break
        workspace_id = ancestor["id"]
    context = {"thread_id": thread, "parent_turn_id": owner["turn_id"],
               "thread_usage_total": owner.get("thread_usage_total"), "workspace_request_id": workspace_id}
    cfg = json.loads(db.execute("SELECT config FROM run").fetchone()[0])
    if cfg["policy"] == "v3":
        driver = db.execute("SELECT response FROM request WHERE item=? AND seq=?",
                            (row["item"], row["seq"] - 1)).fetchone()
        prompt = prompts.continuation(json.loads(driver[0])["text"])
        db.execute("UPDATE request SET prompt=?,digest=? WHERE id=?",
                   (prompt, hashlib.sha256(prompt.encode()).hexdigest(), row["id"]))
    return context


def claim(db, *, item=None, role=None, expected_id=None, native=False):
    with write(db):
        row = next_ready(db, item=item, role=role)
        if row is None or (expected_id is not None and expected_id != row["id"]):
            return None
        context = native_context(db, row) if native else {}
        receipt = encoded({"transport": "codex-app-server"}) if native else None
        db.execute("UPDATE request SET state='dispatched',dispatched=?,receipt=? WHERE id=?",
                   (now(), receipt, row["id"]))
        request = envelope(get_request(db, row["id"]))
        detail = {"prompt_sha256": request["prompt_sha256"]}
        if context:
            detail.update(thread_id=context["thread_id"], parent_turn_id=context["parent_turn_id"])
        event(db, "dispatched", item=row["item"], request=row["id"], detail=detail)
        return {**request, **context}


def get_request(db, rid):
    row = db.execute("SELECT * FROM request WHERE id=?", (rid,)).fetchone()
    if row is None:
        raise EpisodeError(f"unknown request {rid}")
    return row


def attach(db, rid, receipt):
    """Save native handles as soon as known, before a final response is available."""
    with write(db):
        row = get_request(db, rid)
        if row["dispatched"] is None or row["state"] not in ("dispatched", "cancelled", "uncertain"):
            raise EpisodeError("only a dispatched attempt can receive its native observation")
        current = json.loads(row["receipt"] or "{}")
        for key, value in receipt.items():
            if value is not None:
                if current.get(key) not in (None, value):
                    raise EpisodeError(f"conflicting native {key}")
                current[key] = value
        db.execute("UPDATE request SET receipt=? WHERE id=?", (encoded(current), rid))


def validate_response(response, row):
    if not isinstance(response, dict):
        raise EpisodeError("a response must be an object")
    for name in ("text", "model", "effort", "transport", "route_evidence"):
        if not isinstance(response.get(name), str) or not response[name].strip():
            raise EpisodeError(f"missing nonempty response field {name}")
    if response["model"] != row["model"] or response["effort"] != row["effort"]:
        raise EpisodeError("response route differs from the requested model or effort")
    if response.get("prompt_sha256", row["digest"]) != row["digest"]:
        raise EpisodeError("response prompt digest differs from the dispatched request")
    if response["transport"] not in {"session-hosted", "codex-app-server"}:
        raise EpisodeError("unsupported response transport")
    handle = json.loads(row["receipt"] or "{}") if "receipt" in row.keys() else {}
    if response["transport"] == "session-hosted":
        if handle.get("transport") == "codex-app-server" or handle.get("thread_id") or handle.get("turn_id"):
            raise EpisodeError("a native reservation requires a codex-app-server response")
        source = response.get("source_ref")
        if not isinstance(source, str) or not source.strip():
            raise EpisodeError("session-hosted responses require a source_ref identifying the assigned native call")
    if response["transport"] == "codex-app-server":
        if (response["route_evidence"] != "thread_configuration_and_unbroken_turn_stream"
                or not all(handle.get(k) and handle[k] == response.get(k) for k in ("thread_id", "turn_id"))):
            raise EpisodeError("native responses require matching native handles and an uninterrupted route stream")
    usage = response.get("usage")
    if usage is not None and not isinstance(usage, dict):
        raise EpisodeError("usage must be an object or null when the host does not expose it")
    wall = response.get("wall_seconds")
    if wall is not None and (type(wall) not in (float, int) or not math.isfinite(wall) or wall < 0):
        raise EpisodeError("wall_seconds must be finite, nonnegative or null")
    trips = response.get("backend_model_round_trips")
    if trips is not None and (type(trips) is not int or trips < 0):
        raise EpisodeError("backend_model_round_trips must be a measured nonnegative integer or null")


def finish(db, row, owner_text, reason):
    answer = prompts.final_line(owner_text)
    db.execute("UPDATE item SET state='complete',answer=?,final_text=?,reason=? WHERE id=?",
               (answer, owner_text, reason, row["item"]))
    event(db, "owner_result", item=row["item"], request=row["id"], detail={"reason": reason, "answer": answer})


def advance(db, row, text, cfg):
    item = row["item"]
    if row["role"] == "driver":
        prev = db.execute("SELECT response FROM request WHERE item=? AND seq=?", (item, row["seq"] - 1)).fetchone()
        owner_text = json.loads(prev[0])["text"]
        if prompts.driver_action(text, cfg["policy"]) == "ACCEPT":
            finish(db, row, owner_text, "driver_accepted_owner")
        else:
            question = db.execute("SELECT question FROM item WHERE id=?", (item,)).fetchone()[0]
            prompt = prompts.revisit(question, cfg["domain"], owner_text, text, cfg["policy"])
            enqueue(db, item, row["seq"] + 1, "revisit", prompt, cfg)
        return
    if row["role"] == "direct":
        finish(db, row, text, "direct")
        return
    if cfg["policy"] == "v3" and not cfg["max_probes"]:
        finish(db, row, text, "owner_submitted")
        return
    # Each investigation adds one driver followed by one owner revisit.
    reviews = row["seq"] // 2
    check = prompts.requested_check(text)
    should_probe = bool(check) or (reviews == 0 and cfg["review"] == "commitment")
    if should_probe and reviews < cfg["max_probes"]:
        question = db.execute("SELECT question FROM item WHERE id=?", (item,)).fetchone()[0]
        prompt = prompts.driver(question, cfg["domain"], text, cfg["policy"])
        enqueue(db, item, row["seq"] + 1, "driver", prompt, cfg)
    elif check and cfg["policy"] == "v3":
        db.execute("UPDATE item SET state='blocked',reason='probe_limit' WHERE id=?", (item,))
        event(db, "probe_limit", item=item, request=row["id"])
    else:
        finish(db, row, text, "probe_limit" if check else "owner_submitted")


def submit(db, response):
    if not isinstance(response, dict) or not isinstance(response.get("request_id"), str):
        raise EpisodeError("missing response request_id")
    with write(db):
        row = get_request(db, response["request_id"])
        canonical = encoded(response)
        if row["response"] is not None:
            if row["response"] != canonical:
                raise EpisodeError("a different response is already recorded for this request")
            return "duplicate"
        validate_response(response, row)
        if row["dispatched"] is None:
            raise EpisodeError("claim the request before recording a response")
        run = db.execute("SELECT * FROM run").fetchone()
        historical = run["state"] == "stopped" or row["state"] not in ("dispatched", "uncertain")
        db.execute("UPDATE request SET response=?,finished=?,state=? WHERE id=?",
                   (canonical, now(), "historical" if historical else "completed", row["id"]))
        event(db, "historical_response" if historical else "response", item=row["item"], request=row["id"],
              detail={"transport": response["transport"], "model": response["model"]})
        if not historical:
            db.execute("UPDATE item SET state='active',reason=NULL WHERE id=?", (row["item"],))
            advance(db, row, response["text"], json.loads(run["config"]))
        return "historical" if historical else "accepted"


def control(db, command):
    states = {"pause": "paused", "resume": "active", "stop": "stopped"}
    with write(db):
        current = db.execute("SELECT state FROM run").fetchone()[0]
        if current == "stopped" and command != "stop":
            raise EpisodeError("a stopped program cannot be resumed; start a new run")
        if current == states[command]:
            return
        db.execute("UPDATE run SET state=?", (states[command],))
        if command == "stop":
            db.execute("UPDATE request SET state='cancelled' WHERE state IN ('ready','dispatched','uncertain')")
            db.execute("UPDATE item SET state='stopped', reason='user_stop' WHERE state IN ('active','blocked')")
        event(db, command)


def failure(db, rid, reason, *, uncertain=False, observation=None):
    """Failures keep observed data. An unknown native effect is never replayed automatically."""
    if not isinstance(reason, str) or not reason.strip():
        raise EpisodeError("a failure needs its observed reason")
    with write(db):
        row = get_request(db, rid)
        if observation is not None and row["state"] in ("dispatched", "uncertain", "cancelled"):
            receipt = json.loads(row["receipt"] or "{}")
            for key in ("transport", "thread_id", "turn_id"):
                if key in observation and receipt.get(key) not in (None, observation[key]):
                    raise EpisodeError(f"conflicting native {key}")
            db.execute("UPDATE request SET receipt=? WHERE id=?", (encoded({**receipt, **observation}), rid))
            if row["state"] == "cancelled":
                event(db, "cancellation_observed", item=row["item"], request=rid, detail={"reason": reason})
                return
        if row["state"] not in ("dispatched", "uncertain"):
            raise EpisodeError("request is not dispatched or uncertain")
        db.execute("UPDATE request SET state=?,finished=? WHERE id=?",
                   ("uncertain" if uncertain else "failed", None if uncertain else now(), rid))
        db.execute("UPDATE item SET state=?,reason=? WHERE id=?",
                   ("blocked" if uncertain else "failed", reason, row["item"]))
        event(db, "unknown_effect" if uncertain else "provider_failure", item=row["item"], request=rid,
              detail={"reason": reason})


def status(db):
    run = db.execute("SELECT * FROM run").fetchone()
    requested = dict(db.execute("SELECT state,count(*) FROM request GROUP BY state"))
    items = dict(db.execute("SELECT state,count(*) FROM item GROUP BY state"))
    cfg = json.loads(run["config"])
    used = db.execute("SELECT count(*) FROM request WHERE dispatched IS NOT NULL").fetchone()[0]
    state = run["state"]
    if state == "active":
        if not items.get("active", 0):
            if items.get("blocked", 0):
                state = "blocked"
            elif items.get("failed", 0):
                state = "finished_with_failures" if items.get("complete", 0) else "failed"
            else:
                state = "finished"
        elif cfg["max_calls"] is not None and used >= cfg["max_calls"] and not requested.get("dispatched", 0):
            state = "budget_exhausted"
    return {"state": state, "items": items, "requests": requested, "calls_reserved": used, "config": cfg}


def results(db, traces=False):
    records = []
    for row in db.execute("SELECT * FROM item ORDER BY position"):
        record = {k: row[k] for k in ("id", "state", "answer", "final_text", "reason")}
        record["initial_answer"] = None
        calls = []
        for req in db.execute("SELECT * FROM request WHERE item=? ORDER BY seq", (row["id"],)):
            payload = json.loads(req["response"] or "{}")
            receipt = json.loads(req["receipt"] or "{}")
            if req["seq"] == 0 and payload:
                record["initial_answer"] = prompts.final_line(payload["text"])
            call = {"request_id": req["id"], "role": req["role"], "model": req["model"], "effort": req["effort"],
                    "state": req["state"], "prompt_sha256": req["digest"], "started": req["dispatched"],
                    "finished": req["finished"], "transport": payload.get("transport", receipt.get("transport")),
                    "source_ref": payload.get("source_ref"), "route_evidence": payload.get("route_evidence"),
                    "usage": payload.get("usage", receipt.get("usage")),
                    "wall_seconds": payload.get("wall_seconds", receipt.get("wall_seconds"))}
            for key in ("timeout_seconds", "turn_status", "interrupt_status", "backend_model_round_trips",
                        "workspace_evidence"):
                if key in payload or key in receipt:
                    call[key] = payload.get(key, receipt.get(key))
            native = payload if payload.get("thread_id") else receipt
            if native.get("thread_id") and native.get("turn_id"):
                call["source_ref"] = f"{native['thread_id']}/{native['turn_id']}"
            if traces:
                call.update(prompt=req["prompt"], response=payload, native_receipt=receipt)
            calls.append(call)
        record["calls"] = calls
        records.append(record)
    return records
