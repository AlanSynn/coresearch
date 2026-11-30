"""Native protocol fixtures. No network, credentials, or inference."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from core import codex


# A real subprocess exercises JSONL boundaries, events arriving before RPC replies,
# cancelled waits, receipt ordering, and shutdown without acquiring an account.
FAKE = r'''
import json, sys
from pathlib import Path
mode, log = sys.argv[1:]
def send(payload): print(json.dumps(payload), flush=True)
def event(method, **params): send({"method": method, "params": params})
def answer(id, result): send({"id": id, "result": result})
text = {"id": "a", "type": "agentMessage", "phase": "final_answer", "text": "The proof."}
turn = {"id": "tu", "status": "completed", "items": [text]}
for line in sys.stdin:
    msg = json.loads(line)
    method, p = msg["method"], msg.get("params", {})
    with Path(log).open("a") as f: print(method, file=f)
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
        answer(id, {"ordinaryUsageAllowed": None if mode == "unknown" else True,
                    "rateLimits": {"credits": {"hasCredits": mode == "credits", "unlimited": False}}})
    elif method in ("thread/start", "thread/resume"):
        cfg = p["config"]
        assert not cfg["features"]["multi_agent"] and cfg["web_search"] == "disabled"
        assert "hooks" not in cfg["features"]  # Preserve the host's authorization hooks.
        answer(id, {"model": p["model"], "modelProvider": "openai",
                    "reasoningEffort": "high" if mode == "mismatch" else cfg["model_reasoning_effort"],
                    "thread": {"id": "th"}})
    elif method == "turn/start":
        assert p["sandboxPolicy"]["networkAccess"] is False
        if mode == "rpc_error":
            send({"id": id, "error": {"code": -32000, "message": "sensitive account details"}})
            continue
        event("item/completed", threadId="th", turnId="tu",
              item={"type":"agentMessage","id":"c","phase":"commentary","text":"Working."})
        answer(id, {"turn":{"id":"tu"}})
        if mode == "rerouted":
            event("model/rerouted", threadId="th", turnId="tu", fromModel=p["model"], toModel="other")
        elif mode != "wait":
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

    def test_unsigned_catalog_never_authorizes_inference(self):
        with self.fake("noauth"):
            info = codex.probe()
            self.assertEqual(info["models"], {"gpt-6.2-astra": ["max"]})
            self.assertFalse(info["ready"])
            self.assertEqual(info["reason"], "subscription_auth_required")
            with self.assertRaisesRegex(codex.CodexError, "subscription_auth_required"):
                self.call()
        self.assertNotIn("turn/start", self.methods())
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
