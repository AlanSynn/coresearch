"""Subscription-only local Codex App Server adapter (stdio, one outstanding turn).

The caller owns the workspace, its data/tool boundaries, and the durable attempt.
Persist both on_started receipts, including the first one with turn_id=None.
No user account, API key, credit purchase, or fallback model is provisioned here.
Account permission to use the included allowance is a point-in-time observation.
A strict monetary cap also requires the account owner to disable upstream overage.
"""

from __future__ import annotations

from collections import deque
from contextlib import contextmanager, suppress
import hashlib
import json
import math
import os
from pathlib import Path
import queue
import signal
import subprocess
import threading
import time
from typing import Callable


TRANSPORT = "codex-app-server"
_COMMAND = ("codex", "app-server", "--listen", "stdio://")
_NOTICES = {"item/completed", "turn/completed", "model/rerouted", "thread/tokenUsage/updated"}
_USAGE_FIELDS = ("inputTokens", "cachedInputTokens", "cacheWriteInputTokens",
                 "outputTokens", "reasoningOutputTokens", "totalTokens")


class CodexError(RuntimeError):
    """Stable, non-secret failure code. Native stderr and error messages are private."""

    def __init__(self, code: str):
        self.code = code
        self.observation = {}
        self.rpc_rejected = False
        super().__init__(code)


def deadline(timeout: float) -> float:
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be finite and positive")
    return time.monotonic() + timeout


def _native_error(error: dict) -> CodexError:
    # Protocol errors can carry URLs, command output, or account details.
    info = error.get("codexErrorInfo")
    if not info and isinstance(error.get("data"), dict):
        info = error["data"].get("codexErrorInfo")
    if isinstance(info, str) and info in {
        "contextWindowExceeded", "sessionBudgetExceeded", "usageLimitExceeded",
        "rateLimitExceeded", "serverOverloaded", "modelNotFound", "unauthorized",
        "apiKeySpendLimitExceeded", "projectSpendLimitExceeded", "organizationSpendLimitExceeded",
    }:
        return CodexError(info)
    return CodexError("native_error")


class _Server:
    def __init__(self, cwd: Path | None):
        try:
            self.process = subprocess.Popen(
                _COMMAND, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, cwd=cwd, start_new_session=(os.name == "posix"),
            )
        except OSError:
            raise CodexError("cli_unavailable") from None
        self.messages: queue.Queue = queue.Queue(maxsize=64)
        self.outbound: queue.SimpleQueue = queue.SimpleQueue()
        self.ended = threading.Event()
        self.pending: deque = deque()
        self.seq = 0
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.writer = threading.Thread(target=self._write, daemon=True)
        self.reader.start()
        self.writer.start()

    def _put(self, value):
        while not self.ended.is_set():
            try:
                self.messages.put(value, timeout=0.1)
                break
            except queue.Full:
                pass

    def _read(self):
        try:
            # Long artifacts belong in the workspace. Bound each individual RPC frame.
            limit = 32 * 1024 * 1024
            while raw := self.process.stdout.readline(limit + 1):
                if len(raw) > limit:
                    raise ValueError()
                msg = json.loads(raw)
                if not isinstance(msg, dict):
                    raise ValueError()
                if (msg.get("method") == "item/completed"
                        and msg.get("params", {}).get("item", {}).get("type") != "agentMessage"):
                    continue
                if "id" in msg or msg.get("method") in _NOTICES:
                    self._put(msg)
        except (OSError, ValueError):
            self._put(CodexError("invalid_native_stream"))
        finally:
            self._put(CodexError("native_stream_closed"))

    def send(self, value: dict):
        if self.process.poll() is not None:
            raise CodexError("native_stream_closed")
        self.outbound.put(json.dumps(value, ensure_ascii=False).encode() + b"\n")

    def _write(self):
        try:
            while (frame := self.outbound.get()) is not None and not self.ended.is_set():
                self.process.stdin.write(frame)
                self.process.stdin.flush()
        except OSError:
            self._put(CodexError("native_stream_closed"))
        finally:
            with suppress(OSError):
                self.process.stdin.close()

    def receive(self, deadline: float, cancelled: Callable[[], bool] | None = None) -> dict:
        while True:
            if cancelled and cancelled():
                raise CodexError("cancelled")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise CodexError("timeout")
            try:
                msg = self.messages.get(timeout=min(remaining, 0.25) if cancelled else remaining)
            except queue.Empty:
                continue
            if isinstance(msg, CodexError):
                raise msg
            if "id" in msg and "method" in msg:
                # Unattended work has no interactive approvals or host-side tools.
                self.send({"id": msg["id"], "error": {
                    "code": -32601, "message": "Host request is not available in this run",
                }})
                continue
            return msg

    def call(self, method: str, params: dict, deadline: float, cancelled=None) -> dict:
        if time.monotonic() >= deadline:
            raise CodexError("timeout")
        if cancelled and cancelled():
            raise CodexError("cancelled")
        return self.reply(self.start(method, params), deadline, cancelled)

    def start(self, method: str, params: dict) -> int:
        self.seq += 1
        self.send({"id": self.seq, "method": method, "params": params})
        return self.seq

    def reply(self, sequence: int, deadline: float, cancelled=None) -> dict:
        while True:
            msg = self.receive(deadline, cancelled)
            if "method" in msg:
                self.pending.append(msg)
                continue
            if msg.get("id") != sequence or not isinstance(msg.get("result"), dict):
                if msg.get("id") == sequence and isinstance(msg.get("error"), dict):
                    error = _native_error(msg["error"])
                    error.rpc_rejected = True
                    raise error
                raise CodexError("invalid_native_response")
            return msg["result"]

    def notice(self, deadline: float, cancelled=None) -> dict:
        if time.monotonic() >= deadline:
            raise CodexError("timeout")
        if cancelled and cancelled():
            raise CodexError("cancelled")
        return self.pending.popleft() if self.pending else self.receive(deadline, cancelled)

    def close(self):
        self.ended.set()
        self.outbound.put(None)
        try:
            self.process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            with suppress(ProcessLookupError):
                if os.name == "posix":
                    os.killpg(self.process.pid, signal.SIGKILL)
                else:
                    self.process.kill()
            self.process.wait()
        self.writer.join(timeout=1)
        self.reader.join(timeout=1)
        if self.reader.is_alive() and os.name == "posix":
            # A child inherited the pipe from a native process that already exited.
            with suppress(ProcessLookupError):
                os.killpg(self.process.pid, signal.SIGKILL)
            self.reader.join(timeout=1)
        self.process.stdout.close()


@contextmanager
def _server(deadline: float, cwd: Path | None = None):
    rpc = _Server(cwd)
    try:
        rpc.call("initialize", {"clientInfo": {"name": "coresearch", "version": "1"},
                 "capabilities": {"optOutNotificationMethods": [
                     "item/agentMessage/delta", "item/reasoning/textDelta", "item/reasoning/summaryTextDelta",
                     "item/commandExecution/outputDelta", "item/fileChange/outputDelta", "item/plan/delta",
                 ]}}, deadline)
        rpc.send({"method": "initialized"})
        yield rpc
    finally:
        rpc.close()


def _account(rpc: _Server, deadline: float) -> dict:
    account = rpc.call("account/read", {"refreshToken": False}, deadline).get("account") or {}
    return {"transport": TRANSPORT, "auth_type": account.get("type"), "plan_type": account.get("planType")}


def _models(rpc: _Server, deadline: float) -> dict:
    models = {}
    params = {"modelProvider": "openai", "limit": 100}
    cursors = set()
    while True:
        page = rpc.call("model/list", params, deadline)
        for row in page["data"]:
            models[row["model"]] = [e["reasoningEffort"] for e in row["supportedReasoningEfforts"]]
        cursor = page.get("nextCursor")
        if not cursor:
            break
        if cursor in cursors:
            raise CodexError("invalid_model_pagination")
        cursors.add(cursor)
        params["cursor"] = cursor
    return models


def probe(*, timeout: float = 15) -> dict:
    """Read local account, available funding, and catalog without launching inference."""
    end = deadline(timeout)
    info = {"transport": TRANSPORT, "models": {}, "auth_type": None}
    try:
        with _server(end) as rpc:
            info = {**_account(rpc, end), "models": _models(rpc, end)}
            _check_funding(rpc, info, end)
    except CodexError as error:
        return dict(info, ready=False, reason=error.code)
    return dict(info, ready=True, reason=None)


def _check_funding(rpc: _Server, caps: dict, end: float):
    if caps["auth_type"] != "chatgpt":
        raise CodexError("subscription_auth_required")
    if caps["plan_type"] and "usage_based" in caps["plan_type"]:
        raise CodexError("paid_usage_not_authorized")
    limits = rpc.call("account/rateLimits/read", {}, end)
    if limits.get("ordinaryUsageAllowed") is not True:
        raise CodexError("included_usage_not_confirmed")
    # A positive credit balance could be consumed if included usage runs out.
    buckets = [limits.get("rateLimits") or {}, *(limits.get("rateLimitsByLimitId") or {}).values()]
    for bucket in buckets:
        credits = bucket.get("credits") or {}
        if credits.get("hasCredits") or credits.get("unlimited"):
            raise CodexError("paid_usage_not_authorized")


def _check_route(result: dict, model: str, effort: str):
    if (result.get("model"), result.get("modelProvider"), result.get("reasoningEffort")) != (
        model, "openai", effort,
    ):
        raise CodexError("configured_route_mismatch")


def _collect_final(items: list[dict]) -> str:
    messages = [item for item in items if item.get("type") == "agentMessage" and item.get("text")]
    terminal = [item["text"] for item in messages if item.get("phase") == "final_answer"]
    if terminal:
        return terminal[-1]
    if messages and messages[-1].get("phase") is None:
        # Older servers omit phase. Only use the last unphased item of a completed turn.
        return messages[-1]["text"]
    raise CodexError("no_final_answer")


def _usage_delta(total, baseline, *, fresh=False):
    if not isinstance(total, dict) or (not fresh and not isinstance(baseline, dict)):
        return None
    delta = {}
    for key in _USAGE_FIELDS:
        if key in total and (fresh or key in baseline):
            previous = 0 if fresh else baseline[key]
            if type(total[key]) is not int or type(previous) is not int or not 0 <= previous <= total[key]:
                return None
            delta[key] = total[key] - previous
    return delta or None


def _interrupt(rpc: _Server, thread_id: str, turn_id: str, deadline: float) -> str:
    try:
        rpc.call("turn/interrupt", {"threadId": thread_id, "turnId": turn_id}, deadline)
        while True:
            event = rpc.notice(deadline)
            data = event.get("params", {})
            if (event.get("method") == "turn/completed" and data.get("threadId") == thread_id
                    and data.get("turn", {}).get("id") == turn_id):
                return data["turn"].get("status", "unknown")
    except CodexError:
        return "unknown"


@contextmanager
def session(deadline: float, cwd: Path | None = None):
    """Keep native setup and the advertised catalog for this CLI invocation only."""
    with _server(deadline, cwd) as rpc:
        yield NativeSession(rpc)


class NativeSession:
    def __init__(self, rpc):
        self.rpc = rpc
        self.models = None

    def authorize(self, request, deadline):
        _check_funding(self.rpc, _account(self.rpc, deadline), deadline)
        if self.models is None:
            self.models = _models(self.rpc, deadline)
        if request["effort"] not in self.models.get(request["model"], ()):
            raise CodexError("route_unavailable")


def run_request(request: dict, *, workspace: Path, on_started: Callable[[dict], None],
                timeout: float = 600, cancelled: Callable[[], bool] | None = None) -> dict:
    """One independently authorized attempt; the CLI shares setup across a batch."""
    end = deadline(timeout)
    started = end - timeout
    if cancelled and cancelled():
        raise CodexError("cancelled")
    with session(end, workspace) as connection:
        connection.authorize(request, end)
        return run_turn(connection.rpc, request, workspace=workspace, on_started=on_started,
                        started=started, deadline=end, cancelled=cancelled)


def run_turn(rpc, request, *, workspace, on_started, started, deadline, cancelled, project_workspace=False):
    """Run the route just authorized. Client deadlines bound waiting, not backend compute."""
    model, effort, prompt, request_id = (request[k] for k in ("model", "effort", "prompt", "id"))
    if any(not isinstance(v, str) or not v for v in (model, effort, prompt, request_id)):
        raise ValueError("request requires nonempty model, effort, prompt and id")
    workspace = Path(workspace).resolve(strict=True)
    if not workspace.is_dir():
        raise ValueError("workspace must be a directory")
    resume = request.get("thread_id")
    thread_params = {"cwd": str(workspace), "modelProvider": "openai", "model": model,
                     "config": {"model_reasoning_effort": effort}}
    turn_params = {"model": model, "effort": effort, "cwd": str(workspace), "clientUserMessageId": request_id,
                   "input": [{"type": "text", "text": prompt}]}
    if not project_workspace:
        thread_params.update(approvalPolicy="never", sandbox="workspace-write")
        thread_params["config"].update(web_search="disabled", mcp_servers={}, features={
            "multi_agent": False, "apps": False, "plugins": False,
            "memories": False, "browser_use": False, "computer_use": False})
        turn_params["sandboxPolicy"] = {"type": "workspaceWrite", "networkAccess": False,
                                       "excludeSlashTmp": True, "excludeTmpdirEnvVar": True}
    if resume:
        thread_params.update(threadId=resume, excludeTurns=True)
    thread = rpc.call("thread/resume" if resume else "thread/start", thread_params, deadline, cancelled)
    _check_route(thread, model, effort)
    paths = [part["cwd"] for part in (thread, thread["thread"]) if part.get("cwd") is not None]
    if any(not isinstance(path, str) or not Path(path).is_absolute() or Path(path).resolve() != workspace
           for path in paths):
        raise CodexError("configured_workspace_mismatch")
    if project_workspace and not paths:
        raise CodexError("configured_workspace_unconfirmed")
    workspace_evidence = "confirmed_by_thread" if paths else "requested_on_thread_and_turn"
    thread_id = thread["thread"]["id"]
    if resume and thread_id != resume:
        raise CodexError("wrong_thread")
    if resume and request.get("parent_turn_id"):
        # A different client may have appended a turn. Its text and token usage
        # must not be attributed to the owner. Fetch metadata, never history.
        latest = rpc.call("thread/turns/list", {"threadId": thread_id, "limit": 1,
                          "sortDirection": "desc", "itemsView": "notLoaded"}, deadline, cancelled)["data"]
        if not latest or (latest[0]["id"], latest[0]["status"]) != (request["parent_turn_id"], "completed"):
            raise CodexError("thread_changed")
    handle = {"thread_id": thread_id, "turn_id": None}
    if project_workspace:
        handle["workspace"] = str(workspace)
    on_started(handle)
    if cancelled and cancelled():
        raise CodexError("cancelled")
    if time.monotonic() >= deadline:
        raise CodexError("timeout")
    sequence = rpc.start("turn/start", {**turn_params, "threadId": thread_id})
    turn_id, terminal_status, usage_total = None, None, None
    items = {}
    try:
        turn_id = rpc.reply(sequence, deadline, cancelled)["turn"]["id"]
        on_started({"thread_id": thread_id, "turn_id": turn_id})
        while True:
            event = rpc.notice(deadline, cancelled)
            method, data = event.get("method"), event.get("params", {})
            if data.get("threadId") != thread_id:
                continue
            if method == "turn/completed" and data["turn"]["id"] == turn_id:
                terminal = data["turn"]
                terminal_status = terminal["status"]
                if terminal_status == "failed":
                    raise _native_error(terminal.get("error") or {})
                if terminal_status != "completed":
                    raise CodexError("turn_interrupted")
                for item in terminal.get("items", []):
                    if item.get("type") == "agentMessage":
                        items[item["id"]] = item
                break
            if data.get("turnId") != turn_id:
                continue
            if method == "model/rerouted":
                raise CodexError("model_rerouted")
            if method == "thread/tokenUsage/updated":
                usage_total = data["tokenUsage"].get("total")
            if method == "item/completed" and data["item"].get("type") == "agentMessage":
                items[data["item"]["id"]] = data["item"]
        text = _collect_final(list(items.values()))
    except BaseException as cause:
        error = CodexError("operator_interrupted") if isinstance(cause, KeyboardInterrupt) else cause
        rejected = isinstance(error, CodexError) and error.rpc_rejected
        grace = time.monotonic() + 2
        if turn_id is None and isinstance(error, CodexError) and error.code in {"timeout", "cancelled", "operator_interrupted"}:
            # A cancellation or timeout can beat the turn/start acknowledgement.
            # Wait briefly for that same RPC; never launch another turn.
            try:
                turn_id = rpc.reply(sequence, grace)["turn"]["id"]
                on_started({"thread_id": thread_id, "turn_id": turn_id})
            except CodexError as late:
                rejected = late.rpc_rejected
        interrupted = None
        if turn_id and terminal_status is None:
            interrupted = _interrupt(rpc, thread_id, turn_id, grace)
        if isinstance(error, CodexError):
            error.observation.update(workspace_evidence=workspace_evidence,
                                     turn_status=terminal_status or interrupted or ("rejected" if rejected else "unknown"),
                                     interrupt_status=interrupted, thread_usage_total=usage_total,
                                     usage=_usage_delta(usage_total, request.get("thread_usage_total"), fresh=not resume))
            raise error from None
        raise
    return {"request_id": request_id, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "text": text, "model": model, "effort": effort,
            "workspace": str(workspace), "workspace_evidence": workspace_evidence,
            "transport": TRANSPORT, "route_evidence": "thread_configuration_and_unbroken_turn_stream",
            "thread_id": thread_id, "turn_id": turn_id, "thread_usage_total": usage_total,
            "usage": _usage_delta(usage_total, request.get("thread_usage_total"), fresh=not resume),
            "usage_source": "last_reported_cumulative_thread_counts",
            "timeout_seconds": deadline - started, "wall_seconds": time.monotonic() - started}


def reconcile(thread_id: str, turn_id: str | None = None, *,
              request_id: str | None = None, timeout: float = 15) -> dict:
    """Recover status/artifact only, never certify a route across a missing stream.

    A lost turn/start reply may be identified by the exact clientUserMessageId.
    Never claim the latest turn or create a new one on an ambiguous match.
    """
    if not thread_id or not (turn_id or request_id):
        raise ValueError("thread_id and turn_id or request_id are required")
    end = deadline(timeout)
    with _server(end) as rpc:
        thread = rpc.call("thread/read", {"threadId": thread_id, "includeTurns": True}, end)["thread"]
    if thread.get("id") != thread_id:
        raise CodexError("wrong_thread")
    matches = []
    for turn in thread.get("turns", []):
        if turn_id:
            match = turn["id"] == turn_id
        else:
            match = any(i.get("type") == "userMessage" and i.get("clientId") == request_id
                        for i in turn.get("items", []))
        if match:
            matches.append(turn)
    result = {"thread_id": thread_id, "turn_id": turn_id, "status": "unknown", "text": None,
              "transport": TRANSPORT, "route_evidence": "incomplete_turn_stream"}
    if len(matches) == 1:
        turn = matches[0]
        result.update(turn_id=turn["id"], status=turn["status"])
        if turn["status"] == "completed":
            with suppress(CodexError):
                result["text"] = _collect_final(turn.get("items", []))
    return result
