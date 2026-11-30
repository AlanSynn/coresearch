"""Held-out behavior checks for the two frozen engineering issues."""
import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path


def install_peer(root):
    peer = Path(__file__).resolve().with_name("peer.py")
    entry = root / "codex"
    entry.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(peer))}\n",
                     encoding="utf-8")
    entry.chmod(0o755)
    os.environ.update(PATH=str(root) + os.pathsep + os.environ["PATH"],
                      CORE_EVAL_PEER_LOG=str(root / "peer.log"), CORE_EVAL_SIGNED_IN="0",
                      CORE_EVAL_TOTALS='{"totalTokens": 8}')


def check(output, name, observed, expected):
    output[name] = {"passed": observed == expected, "observed": observed, "expected": expected}


def cli(checkout, *args, data=None):
    result = subprocess.run([sys.executable, "-B", "-m", "core", *map(str, args)],
                            cwd=checkout, input=json.dumps(data) if data is not None else None,
                            text=True, capture_output=True, timeout=15)
    return result.returncode, json.loads(result.stdout) if result.stdout.strip() else None, result.stderr


def require_ok(result):
    code, payload, error = result
    if code:
        raise RuntimeError(f"fixture setup failed ({code}): {error}")
    return payload


def idle_checks(checkout, root):
    output = {}
    states = ("finished", "paused", "stopped", "budget_exhausted", "in_flight", "in_flight_at_cap")
    for state in states:
        run = root / state
        extra = []
        if state == "budget_exhausted":
            extra = ["--review", "commitment", "--max-calls", "1"]
        elif state == "in_flight_at_cap":
            # A second request remains ready, but no dispatch slot is available.
            questions = root / "two.jsonl"
            questions.write_text('{"id":"a","question":"A?"}\n{"id":"b","question":"B?"}\n')
            extra = ["--questions", str(questions), "--max-calls", "1"]
        if state != "in_flight_at_cap":
            extra = ["--question", "A?", *extra]
        require_ok(cli(checkout, "init", run, *extra))
        if state in {"paused", "stopped"}:
            require_ok(cli(checkout, "pause" if state == "paused" else "stop", run))
        else:
            request = require_ok(cli(checkout, "next", run))
            if state in {"finished", "budget_exhausted"}:
                received = {"request_id": request["id"], "text": "FINAL: 7",
                            "model": request["model"], "effort": request["effort"],
                            "transport": "session-hosted", "source_ref": state,
                            "route_evidence": "offline setup fixture"}
                require_ok(cli(checkout, "submit", run, data=received))
        before = require_ok(cli(checkout, "status", run))
        log = root / "peer.log"
        log.write_text("")
        code, summary, _ = cli(checkout, "run", run)
        after = require_ok(cli(checkout, "status", run))
        check(output, state, [code, before == summary, before == after, log.read_text().splitlines()],
              [1 if state == "budget_exhausted" else 0, True, True, []])

    run = root / "admissible"
    require_ok(cli(checkout, "init", run, "--question", "A?", "--mode", "direct"))
    code, _, error = cli(checkout, "run", run)
    before = require_ok(cli(checkout, "status", run))
    check(output, "available_signed_out", [code != 0, "subscription_auth_required" in error,
                                           before["calls_reserved"]], [True, True, 0])
    os.environ["CORE_EVAL_SIGNED_IN"] = "1"
    log.write_text("")
    code, summary, _ = cli(checkout, "run", run)
    check(output, "available_authorized", [code, (summary or {}).get("state"),
                                          (summary or {}).get("calls_reserved"),
                                          log.read_text().splitlines().count("turn/start")],
          [0, "finished", 1, 1])
    return output


def usage_checks(checkout, root):
    sys.path.insert(0, str(checkout))
    from core import codex
    os.environ["CORE_EVAL_SIGNED_IN"] = "1"
    totals = {"cachedInputTokens": 41, "inputTokens": 73, "outputTokens": 15, "totalTokens": 88}
    cases = [
        ("partial_overlap", True, {"inputTokens": 60, "outputTokens": 10, "totalTokens": 70},
         {"inputTokens": 13, "outputTokens": 5, "totalTokens": 18}),
        ("disjoint", True, {"reasoningOutputTokens": 3}, None),
        ("empty_snapshot", True, {}, None),
        ("missing_snapshot", True, None, None),
        ("zero_delta", True, {"totalTokens": 88}, {"totalTokens": 0}),
        ("decreasing", True, {"inputTokens": 76, "totalTokens": 80}, None),
        ("malformed", True, {"inputTokens": False, "totalTokens": 80}, None),
        ("fresh", False, None, totals),
    ]
    output = {}
    for name, resumed, baseline, expected in cases:
        request = {"id": name, "model": "gpt-6.2-astra", "effort": "max", "prompt": "fixture"}
        if resumed:
            request["thread_id"] = "fixture-thread"
        if baseline is not None:
            request["thread_usage_total"] = baseline
        os.environ["CORE_EVAL_TOTALS"] = json.dumps(totals)
        receipt = codex.run_request(request, workspace=root, on_started=lambda _: None, timeout=5)
        check(output, name, [receipt.get("usage"), receipt.get("thread_usage_total"), receipt.get("text")],
              [expected, totals, "FINAL: 7"])
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=("idle-run", "resumed-usage"))
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    checkout = args.checkout.resolve(strict=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        install_peer(root)
        checks = (idle_checks if args.task == "idle-run" else usage_checks)(checkout, root)
    print(json.dumps(checks, indent=2, sort_keys=True))
    return int(any(not case["passed"] for case in checks.values()))


if __name__ == "__main__":
    raise SystemExit(main())
