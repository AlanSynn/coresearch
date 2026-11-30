"""Run from the checkout with python -m core."""
import argparse
import json
import sqlite3
import sys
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
    init.add_argument("--policy", choices=["v1", "v2"], default="v1")
    init.add_argument("--max-probes", type=int, default=1, help="maximum driver investigations per question")
    init.add_argument("--max-calls", type=int, help="maximum dispatches across all questions and roles")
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
        if name == "export":
            c.add_argument("--traces", action="store_true", help="include full prompts, findings and native receipts")
        if name in {"run", "reconcile"}:
            c.add_argument("--timeout", type=float, default=600, help="wall-clock timeout per native call")
        if name == "reconcile":
            c.add_argument("request_id")
    commands.add_parser("probe", help="inspect local Codex account and protocol without inference")
    return p


def run_native(db, directory, timeout):
    from . import codex
    # Inspect the account before reserving a live attempt. A catalog entry is not
    # proof of a signed-in, included-usage route.
    info = codex.probe()
    if not info.get("ready"):
        raise engine.EpisodeError("Codex subscription route unavailable: " + str(info.get("reason", info)))
    while request := engine.claim(db):
        directory_for_work = directory / "attempts" / request["id"]
        if request["role"] == "revisit":
            previous = db.execute("""SELECT id,response FROM request WHERE item=? AND seq<?
                                     AND role IN ('owner','revisit') AND state='completed'
                                     ORDER BY seq DESC LIMIT 1""", (request["item_id"], request["sequence"])).fetchone()
            if previous:
                observation = json.loads(previous["response"])
                if observation["transport"] == "codex-app-server" and observation.get("thread_id"):
                    request["thread_id"] = observation["thread_id"]
                    request["thread_usage_total"] = observation.get("thread_usage_total")
                    first = db.execute("SELECT id FROM request WHERE item=? AND seq=0",
                                       (request["item_id"],)).fetchone()
                    directory_for_work = directory / "attempts" / first["id"]
        directory_for_work.mkdir(parents=True, exist_ok=bool(request.get("thread_id")))
        try:
            response = codex.run_request(
                request, workspace=directory_for_work,
                on_started=lambda handle: engine.attach(db, request["id"], handle), timeout=timeout,
                cancelled=lambda: engine.get_request(db, request["id"])["state"] == "cancelled")
        except codex.CodexError as error:
            # Once a turn or external job might exist, retain its receipt for
            # inspection. An automatic retry could spend the same budget twice.
            row = engine.get_request(db, request["id"])
            if row["state"] == "dispatched":
                engine.failure(db, request["id"], str(error), uncertain=row["receipt"] is not None)
            print(f"core: {error}", file=sys.stderr)
            if error.code in {"subscription_auth_required", "included_usage_not_confirmed", "paid_usage_not_authorized",
                              "unauthorized", "usageLimitExceeded", "rateLimitExceeded", "sessionBudgetExceeded",
                              "apiKeySpendLimitExceeded", "projectSpendLimitExceeded", "organizationSpendLimitExceeded"}:
                break
            continue
        engine.submit(db, response)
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
                emit([engine.envelope(r) for r in db.execute(
                    "SELECT * FROM request WHERE state='dispatched' ORDER BY dispatched,id")])
            elif args.command == "submit":
                data = args.response.read_text(encoding="utf-8") if args.response else sys.stdin.read()
                emit({"result": engine.submit(db, json.loads(data))})
            elif args.command == "fail":
                engine.failure(db, args.request_id, args.reason)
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
                return run_native(db, args.directory, args.timeout)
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
