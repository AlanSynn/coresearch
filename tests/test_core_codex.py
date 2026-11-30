"""Native protocol fixtures. No network, credentials, or inference."""

import json
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from core import codex, engine
from core.__main__ import run_native


# A real subprocess exercises JSONL boundaries, events arriving before RPC replies,
# cancelled waits, receipt ordering, and shutdown without acquiring an account.
FAKE = r'''
import json, sys, time
from pathlib import Path
mode, log = sys.argv[1:]
def send(payload): print(json.dumps(payload), flush=True)
def event(method, **params): send({"method": method, "params": params})
def answer(id, result): send({"id": id, "result": result})
text = {"id": "a", "type": "agentMessage", "phase": "final_answer", "text": "The proof."}
turn = {"id": "tu", "status": "completed", "items": [text]}
funding_reads = 0
for line in sys.stdin:
    msg = json.loads(line)
    method, p = msg["method"], msg.get("params", {})
    with Path(log).open("a") as f: print(method, file=f)
    with Path(log + ".jsonl").open("a") as f: print(json.dumps(msg), file=f)
    if "id" not in msg: continue
    id = msg["id"]
    if method == "initialize": answer(id, {})
    elif method == "account/read":
        account = None if mode == "noauth" else {"type": "apiKey" if mode == "apikey" else "chatgpt", "planType": "pro", "email": "private@example.com"}
        answer(id, {"account": account})
    elif method == "model/list":
        if "cursor" not in p:
            answer(id, {"data": [], "nextCursor": "more"})
        else:
            answer(id, {"data": [{"model": "gpt-6.2-astra", "supportedReasoningEfforts": [{"reasoningEffort": "max"}]}]})
    elif method == "account/rateLimits/read":
        funding_reads += 1
        answer(id, {"ordinaryUsageAllowed": None if mode == "unknown" or (mode == "revoked" and funding_reads > 1) else True,
                    "rateLimits": {"credits": {"hasCredits": mode == "credits", "unlimited": False}}})
    elif method in ("thread/start", "thread/resume"):
        cfg = p["config"]
        if mode in ("project", "project_missing_cwd"):
            assert "approvalPolicy" not in p and "sandbox" not in p
            assert cfg == {"model_reasoning_effort": "max"}
        else:
            assert not cfg["features"]["multi_agent"] and cfg["web_search"] == "disabled"
            assert "hooks" not in cfg["features"]  # Preserve the host's authorization hooks.
        if method == "thread/resume":
            assert p["excludeTurns"]
        result = {"model": p["model"], "modelProvider": "openai", "cwd": p["cwd"],
                  "reasoningEffort": "high" if mode == "mismatch" else cfg["model_reasoning_effort"],
                  "thread": {"id": "th"}}
        if mode in ("missing_cwd","project_missing_cwd","nested_cwd"):
            del result["cwd"]
        if mode == "nested_cwd":
            result["thread"]["cwd"] = p["cwd"]
        if mode == "wrong_cwd":
            result["cwd"] = str(Path(p["cwd"]).parent)
        if mode == "conflicting_cwd":
            result["thread"]["cwd"] = str(Path(p["cwd"]).parent)
        answer(id, result)
    elif method == "thread/turns/list":
        assert p["limit"] == 1 and p["itemsView"] == "notLoaded"
        answer(id, {"data": [{"id": "changed" if mode == "changed" else "prior", "status":"completed"}]})
    elif method == "turn/start":
        if mode == "project":
            assert "sandboxPolicy" not in p
        else:
            assert p["sandboxPolicy"]["networkAccess"] is False
        if mode == "rpc_error":
            send({"id": id, "error": {"code": -32000, "message": "sensitive account details"}})
            continue
        if mode == "no_ack":
            continue
        if mode == "late_ack":
            while not Path(log + ".cancel").exists(): time.sleep(0.005)
        event("item/completed", threadId="th", turnId="tu",
              item={"type":"agentMessage","id":"c","phase":"commentary","text":"Working."})
        answer(id, {"turn":{"id":"tu"}})
        if mode == "rerouted":
            event("model/rerouted", threadId="th", turnId="tu", fromModel=p["model"], toModel="other")
        elif mode not in ("wait", "late_ack"):
            event("model/rerouted", threadId="th", turnId="other", fromModel="A", toModel="B")
            event("thread/tokenUsage/updated", threadId="th", turnId="tu",
                  tokenUsage={"total": {"inputTokens": 30, "outputTokens": 20, "totalTokens": 50},
                              "last": {"totalTokens": 4}})
            event("item/completed", threadId="th", turnId="tu", item=text)
            event("turn/completed", threadId="th", turn={"id":"tu","status":"completed","items":[]})
    elif method == "turn/interrupt":
        answer(id, {})
        event("turn/completed", threadId="th", turn={"id":"tu","status":"interrupted","items":[]})
    elif method == "thread/read":
        turns = [dict(turn, items=[{"type":"userMessage","clientId":"req"}, text])]
        if mode == "ambiguous": turns.append(dict(turns[0], id="other"))
        answer(id, {"thread":{"id":"th","turns":turns}})
'''


class CodexTransportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.script = self.work / "fixture.py"
        self.script.write_text(FAKE, encoding="utf-8")
        self.log = self.work / "methods"
        self.request = {"id": "req", "model": "gpt-6.2-astra", "effort": "max", "prompt": "prove"}
        self.handles = []

    def fake(self, mode):
        self.log.write_text("", encoding="utf-8")
        return patch.object(codex, "_COMMAND", (sys.executable, str(self.script), mode, str(self.log)))

    def call(self, **opts):
        return codex.run_request(self.request, workspace=self.work,
                                 on_started=self.handles.append, **opts)

    def methods(self):
        return self.log.read_text().splitlines()

    def ledger(self, name="ledger", *, count=1, **cfg):
        directory = self.work / name
        engine.initialize(directory, [{"id": str(i), "question": "Fix the parser."} for i in range(count)], cfg)
        db = engine.connect(directory)
        self.addCleanup(db.close)
        return db, directory

    def run_cli(self, db, directory, timeout=5, workspace=None):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return run_native(db, directory, timeout, workspace)

    def test_unsigned_catalog_never_authorizes_inference(self):
        with self.fake("noauth"):
            info = codex.probe()
            self.assertEqual(info["models"], {"gpt-6.2-astra": ["max"]})
            self.assertFalse(info["ready"])
            self.assertEqual(info["reason"], "subscription_auth_required")
            with self.assertRaisesRegex(codex.CodexError, "subscription_auth_required"):
                self.call()
        self.assertNotIn("turn/start", self.methods())
        self.assertEqual(self.methods().count("model/list"), 2)  # Explicit probe only.
        self.assertFalse(self.handles)

    def test_funding_and_exact_effort_fail_before_turn_start(self):
        for mode, reason in (("apikey", "subscription_auth_required"),
                             ("unknown", "included_usage_not_confirmed"),
                             ("credits", "paid_usage_not_authorized"),
                             ("mismatch", "configured_route_mismatch")):
            with self.subTest(mode=mode), self.fake(mode):
                with self.assertRaisesRegex(codex.CodexError, reason):
                    self.call()
                self.assertNotIn("turn/start", self.methods())
        self.request["effort"] = "unsupported"
        with self.fake("normal"), self.assertRaisesRegex(codex.CodexError, "route_unavailable"):
            self.call()
        self.assertNotIn("thread/start", self.methods())

    def test_final_text_route_usage_and_both_receipts(self):
        with self.fake("normal"):
            info = codex.probe()
            result = self.call()
        self.assertTrue(info["ready"])
        self.assertNotIn("private@example.com", json.dumps(info))
        self.assertEqual(result["text"], "The proof.")
        self.assertEqual(result["usage"]["totalTokens"], 50)
        self.assertEqual(result["model"], self.request["model"])
        self.assertEqual(result["effort"], "max")
        self.assertTrue(result["route_evidence"])
        self.assertEqual(self.handles, [{"thread_id":"th","turn_id":None}, {"thread_id":"th","turn_id":"tu"}])

    def test_resume_does_not_count_prior_tokens(self):
        self.request["thread_id"] = "th"
        with self.fake("normal"):
            self.assertIsNone(self.call()["usage"])
        self.request["thread_usage_total"] = {"inputTokens": 20, "outputTokens": 10, "totalTokens": 30}
        with self.fake("normal"):
            res = self.call()
        self.assertEqual(res["usage"]["totalTokens"], 20)
        self.assertIn("thread/resume", self.methods())
        self.request["thread_usage_total"] = {"totalTokens": 30}
        with self.fake("normal"):
            self.assertEqual(self.call()["usage"], {"totalTokens": 20})
        self.request["parent_turn_id"] = "prior"
        with self.fake("changed"), self.assertRaisesRegex(codex.CodexError, "thread_changed"):
            self.call()
        self.assertNotIn("turn/start", self.methods())

    def test_idle_or_paused_run_starts_no_native_process(self):
        db, directory = self.ledger(mode="direct")
        with self.fake("normal"):
            self.assertEqual(self.run_cli(db, directory), 0)
        for state in ("finished", "paused"):
            if state == "paused":
                engine.control(db, "pause")
            with self.fake("noauth"):
                self.assertEqual(self.run_cli(db, directory), 0)
                self.assertEqual(self.methods(), [])

    def test_batch_reuses_setup_and_rechecks_funding_before_each_reservation(self):
        db, directory = self.ledger(count=2, mode="direct")
        with self.fake("normal"):
            self.assertEqual(self.run_cli(db, directory), 0)
        counts = {m: self.methods().count(m) for m in ("initialize", "model/list", "account/read",
                                                       "account/rateLimits/read", "turn/start")}
        self.assertEqual(list(counts.values()), [1, 2, 2, 2, 2])
        self.assertEqual(engine.status(db)["calls_reserved"], 2)
        db, directory = self.ledger("revoked", count=2, mode="direct")
        with self.fake("revoked"), self.assertRaisesRegex(codex.CodexError, "included_usage_not_confirmed"):
            self.run_cli(db, directory)
        self.assertEqual(self.methods().count("turn/start"), 1)
        self.assertEqual(engine.status(db)["calls_reserved"], 1)
        self.assertIsNotNone(engine.next_ready(db))

    def test_project_workspace_passes_raw_task_and_preserves_host_permissions(self):
        project = self.work / "project"
        project.mkdir()
        db, directory = self.ledger(domain="general", mode="direct", policy="v3")
        with self.fake("project"):
            self.assertEqual(self.run_cli(db, directory, workspace=project), 0)
        traffic = [json.loads(line) for line in Path(str(self.log) + ".jsonl").read_text().splitlines()]
        starts = [msg["params"] for msg in traffic if msg["method"] == "thread/start"]
        turns = [msg["params"] for msg in traffic if msg["method"] == "turn/start"]
        self.assertEqual(starts[0]["cwd"], str(project))
        self.assertEqual(turns[0]["input"], [{"type":"text", "text":"Fix the parser."}])
        self.assertFalse((directory / "attempts").exists())
        db, directory = self.ledger("math", domain="math", policy="v3")
        with self.fake("project"), self.assertRaisesRegex(engine.EpisodeError, "--workspace"):
            self.run_cli(db, directory, workspace=project)
        self.assertEqual(self.methods(), [])
        self.assertEqual(engine.status(db)["calls_reserved"], 0)

    def test_research_cwd_mismatch_stops_before_turn_and_missing_evidence_is_explicit(self):
        for mode in ("wrong_cwd", "conflicting_cwd"):
            with self.subTest(mode=mode), self.fake(mode), self.assertRaisesRegex(codex.CodexError, "workspace_mismatch"):
                self.call()
            self.assertNotIn("turn/start", self.methods())
        for mode, expected in (("missing_cwd", "requested_on_thread_and_turn"), ("nested_cwd", "confirmed_by_thread")):
            with self.subTest(mode=mode), self.fake(mode):
                self.assertEqual(self.call()["workspace_evidence"], expected)
        traffic = map(json.loads, Path(str(self.log) + ".jsonl").read_text().splitlines())
        self.assertTrue(all(msg["params"]["cwd"] == str(self.work) for msg in traffic if msg["method"] == "turn/start"))
        db, directory = self.ledger(domain="general", mode="direct", policy="v3")
        with self.fake("project_missing_cwd"):
            self.assertEqual(self.run_cli(db, directory, workspace=self.work), 1)
            self.assertNotIn("turn/start", self.methods())
        self.assertEqual(engine.results(db)[0]["reason"], "configured_workspace_unconfirmed")

    def test_timeout_records_known_interrupt_and_unknown_start_without_replay(self):
        for mode, state, observed in (("wait", "failed", "interrupted"), ("no_ack", "blocked", "unknown")):
            db, directory = self.ledger(mode, mode="direct", max_calls=1)
            with self.fake(mode):
                self.assertEqual(self.run_cli(db, directory, timeout=0.4), 1)
                self.assertEqual(self.run_cli(db, directory, timeout=0.4), 1)
                self.assertEqual(self.methods().count("turn/start"), 1)
            record = engine.results(db, traces=True)[0]["calls"][0]
            self.assertEqual(record["turn_status"], observed)
            self.assertEqual(record["timeout_seconds"], 0.4)
            self.assertGreaterEqual(record["wall_seconds"], 0.4)
            self.assertEqual(record["native_receipt"]["end_reason"], "timeout")
            self.assertEqual(engine.status(db)["state"], state)

    def test_stop_racing_with_start_ack_persists_and_interrupts_the_exact_turn(self):
        db, directory = self.ledger(mode="direct")
        from concurrent.futures import ThreadPoolExecutor
        from contextlib import closing
        import time
        def stop_after_dispatch():
            limit = time.monotonic() + 3
            while "turn/start" not in self.methods():
                if time.monotonic() >= limit:
                    self.fail("turn did not start")
                time.sleep(0.01)
            with closing(engine.connect(directory)) as other:
                engine.control(other, "stop")
            # Let the client observe the stop while the acknowledgement is outstanding.
            time.sleep(0.3)
            Path(str(self.log) + ".cancel").touch()
        with self.fake("late_ack"), ThreadPoolExecutor(max_workers=1) as pool:
            stopped = pool.submit(stop_after_dispatch)
            self.assertEqual(self.run_cli(db, directory), 0)
            stopped.result()
        record = engine.results(db, traces=True)[0]
        self.assertIsNone(record["answer"])
        self.assertEqual(record["state"], "stopped")
        self.assertEqual(record["calls"][0]["source_ref"], "th/tu")
        self.assertEqual(record["calls"][0]["interrupt_status"], "interrupted")
        self.assertEqual(self.methods().count("turn/interrupt"), 1)

    def test_reroute_timeout_and_cancellation_interrupt_the_exact_turn(self):
        for mode, reason in (("rerouted", "model_rerouted"), ("wait", "timeout"), ("wait", "cancelled")):
            with self.subTest(reason=reason), self.fake(mode):
                self.handles.clear()
                cancelled = (lambda: len(self.handles) == 2) if reason == "cancelled" else None
                with self.assertRaisesRegex(codex.CodexError, reason):
                    self.call(timeout=0.7, cancelled=cancelled)
                self.assertIn("turn/interrupt", self.methods())
        with self.fake("normal"), self.assertRaisesRegex(codex.CodexError, "cancelled"):
            self.call(cancelled=lambda: True)
        self.assertEqual(self.methods(), [])

    def test_rpc_errors_do_not_disclose_provider_message(self):
        with self.fake("rpc_error"), self.assertRaises(codex.CodexError) as err:
            self.call()
        self.assertEqual(str(err.exception), "native_error")
        self.assertEqual(self.handles, [{"thread_id": "th", "turn_id": None}])

    def test_reconcile_by_persisted_message_id_never_replays_or_attests_route(self):
        with self.fake("normal"):
            result = codex.reconcile("th", request_id="req")
            missing = codex.reconcile("th", "wrong-turn")
        self.assertEqual(result["text"], "The proof.")
        self.assertEqual(result["turn_id"], "tu")
        self.assertEqual(result["route_evidence"], "incomplete_turn_stream")
        self.assertEqual(missing["status"], "unknown")
        self.assertNotIn("turn/start", self.methods())
        with self.fake("ambiguous"):
            self.assertEqual(codex.reconcile("th", request_id="req")["status"], "unknown")
