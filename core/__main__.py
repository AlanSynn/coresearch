"""Run from the checkout with python -m core."""
import argparse
import json
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

from . import engine


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))


def parser():
    p = argparse.ArgumentParser(prog="core", description="Run a research episode with a named owner.")
    commands = p.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="create a new run without invoking a model")
    init.add_argument("directory", type=Path)
    questions = init.add_mutually_exclusive_group(required=True)
    questions.add_argument("--questions", type=Path, help="JSONL with exactly id and question per line")
    questions.add_argument("--question", help="single research objective or math question")
    init.add_argument("--mode", choices=["direct", "research"], default="research")
    init.add_argument("--owner", default="gpt-6.2-astra")
    init.add_argument("--driver", default="gpt-6.2-sol")
    init.add_argument("--effort", default="max")
    init.add_argument("--driver-effort")
    init.add_argument("--domain", choices=["general", "math"], default="math")
    init.add_argument("--review", choices=["adaptive", "commitment"], default="adaptive")
    init.add_argument("--policy", choices=["v1", "v2", "v3"], default="v1")
    init.add_argument("--max-probes", type=int, default=1, help="maximum driver investigations per question")
    init.add_argument("--max-calls", type=int, help="maximum logical dispatch reservations, including uncertain attempts")
    for name, help_ in (
        ("next", "reserve one pending native call and print its exact question-only envelope"),
        ("pending", "inspect already dispatched calls; never dispatch them a second time implicitly"),
        ("submit", "record an authenticated native result or a host-declared receipt"),
        ("fail", "record a terminal provider error without silently retrying"),
        ("status", "show durable research and execution state"),
        ("export", "export results and measured work as JSON"),
        ("pause", "stop new dispatches, preserving work in flight"),
        ("resume", "resume a paused program"), ("stop", "revoke subsequent research decisions"),
        ("events", "inspect the append-only decision and execution log"),
        ("run", "run pending requests with the local subscription-only Codex App Server"),
        ("reconcile", "inspect native handles from a past dispatch before any retry"),
    ):
        c = commands.add_parser(name, help=help_)
        c.add_argument("directory", type=Path)
        if name == "next":
            c.add_argument("--item")
            c.add_argument("--role", choices=["direct", "owner", "driver", "revisit"])
        if name == "submit":
            c.add_argument("response", nargs="?", type=Path, help="response JSON, or stdin if omitted")
        if name == "fail":
            c.add_argument("request_id")
            c.add_argument("reason")
            c.add_argument("--uncertain", action="store_true", help="retain a possible native effect for reconciliation")
        if name == "export":
            c.add_argument("--traces", action="store_true", help="include full prompts, findings and native receipts")
        if name in {"run", "reconcile"}:
            c.add_argument("--timeout", type=float, default=600, help="local wait deadline in seconds; interruption and cleanup can take longer")
        if name == "run":
            c.add_argument("--workspace", type=Path, help="existing project for a general v3 direct or zero-probe run")
        if name == "reconcile":
            c.add_argument("request_id")
    commands.add_parser("probe", help="inspect local Codex account and protocol without inference")
    return p


def native_attempt(db, directory, workspace, request, rpc, deadline, timeout):
    from . import codex
    rid = request["id"]
    started = deadline - timeout
    attempt = workspace or directory / "attempts" / request.get("workspace_request_id", rid)

    def cancelled():
        return db.execute("SELECT state FROM request WHERE id=?", (rid,)).fetchone()[0] == "cancelled"

    try:
        if workspace is None:
            try:
                attempt.mkdir(parents=True, exist_ok=bool(request.get("thread_id")))
            except OSError:
                raise codex.CodexError("workspace_error") from None
        response = codex.run_turn(rpc, request, workspace=attempt,
                                  on_started=lambda handle: engine.attach(db, rid, handle),
                                  started=started, deadline=deadline, cancelled=cancelled,
                                  project_workspace=workspace is not None)
    except (codex.CodexError, KeyboardInterrupt) as error:
        code = error.code if isinstance(error, codex.CodexError) else "operator_interrupted"
        handle = json.loads(engine.get_request(db, rid)["receipt"] or "{}")
        default_status = "unknown" if isinstance(error, KeyboardInterrupt) and handle.get("thread_id") else "not_started"
        detail = {"transport": codex.TRANSPORT, "timeout_seconds": timeout,
                  "wall_seconds": time.monotonic() - started, "end_reason": code,
                  "turn_status": default_status, **getattr(error, "observation", {})}
        engine.failure(db, rid, code, uncertain=detail["turn_status"] == "unknown", observation=detail)
        print(f"core: {code}", file=sys.stderr)
        return code
    engine.submit(db, response)
    return None


def run_native(db, directory, timeout, workspace=None):
    if workspace is not None:
        cfg = json.loads(db.execute("SELECT config FROM run").fetchone()[0])
        if (cfg["domain"] != "general" or cfg["policy"] != "v3"
                or (cfg["mode"] != "direct" and cfg["max_probes"] > 0)):
            raise engine.EpisodeError("--workspace requires a general v3 direct or zero-probe run")
        workspace = workspace.resolve(strict=True)
        if not workspace.is_dir():
            raise engine.EpisodeError("--workspace must be an existing directory")
    candidate = engine.next_ready(db)
    while candidate:
        from . import codex
        end = codex.deadline(timeout)
        with codex.session(end, workspace or directory) as connection:
            while candidate:
                # Preflight does not reserve budget or hold a SQLite write lock.
                # Recheck admission under the lock in case another runner won.
                connection.authorize(candidate, end)
                request = engine.claim(db, expected_id=candidate["id"], native=True)
                error = native_attempt(db, directory, workspace, request, connection.rpc, end, timeout) if request else None
                if error == "operator_interrupted":
                    emit(engine.status(db))
                    return 130
                if error in {"unauthorized", "usageLimitExceeded", "rateLimitExceeded", "sessionBudgetExceeded",
                             "apiKeySpendLimitExceeded", "projectSpendLimitExceeded", "organizationSpendLimitExceeded"}:
                    emit(engine.status(db))
                    return 1
                candidate = engine.next_ready(db)
                if error:
                    # A lost RPC can still deliver events. Isolate the next
                    # independent attempt on a fresh connection, never retry this one.
                    break
                end = codex.deadline(timeout)
    summary = engine.status(db)
    emit(summary)
    return 1 if summary["state"] in {"blocked", "budget_exhausted", "failed", "finished_with_failures"} else 0


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "probe":
            from . import codex
            emit(codex.probe())
            return 0
        if args.command == "init":
            if args.questions:
                qs = [json.loads(line) for line in args.questions.read_text(encoding="utf-8").splitlines() if line.strip()]
            else:
                qs = [{"id": "question", "question": args.question}]
            keys = ("mode", "owner", "driver", "effort", "driver_effort", "domain", "review", "policy",
                    "max_probes", "max_calls")
            engine.initialize(args.directory, qs, {k: getattr(args, k) for k in keys})
            with closing(engine.connect(args.directory)) as db:
                emit(engine.status(db))
            return 0
        with closing(engine.connect(args.directory)) as db:
            if args.command == "next":
                emit(engine.claim(db, item=args.item, role=args.role))
            elif args.command == "pending":
                emit([{**engine.envelope(r), "state": r["state"], "native_receipt": json.loads(r["receipt"] or "{}")}
                      for r in db.execute(
                    "SELECT * FROM request WHERE state IN ('dispatched','uncertain') ORDER BY dispatched,id")])
            elif args.command == "submit":
                data = args.response.read_text(encoding="utf-8") if args.response else sys.stdin.read()
                emit({"result": engine.submit(db, json.loads(data))})
            elif args.command == "fail":
                engine.failure(db, args.request_id, args.reason, uncertain=args.uncertain)
                emit(engine.status(db))
            elif args.command == "status":
                emit(engine.status(db))
            elif args.command == "export":
                emit(engine.results(db, args.traces))
            elif args.command in {"pause", "resume", "stop"}:
                engine.control(db, args.command)
                emit(engine.status(db))
            elif args.command == "events":
                emit([{**dict(r), "detail": json.loads(r["detail"])} for r in db.execute("SELECT * FROM event ORDER BY seq")])
            elif args.command == "run":
                return run_native(db, args.directory, args.timeout, args.workspace)
            elif args.command == "reconcile":
                from . import codex
                row = engine.get_request(db, args.request_id)
                handle = json.loads(row["receipt"] or "{}")
                if not handle.get("thread_id"):
                    raise engine.EpisodeError("a native thread handle is required for reconciliation")
                emit(codex.reconcile(handle["thread_id"], handle.get("turn_id"), request_id=args.request_id,
                                     timeout=args.timeout))
        return 0
    except (ValueError, OSError, RuntimeError, sqlite3.Error) as error:
        print(f"core: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
