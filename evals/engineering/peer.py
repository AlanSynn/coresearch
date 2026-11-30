"""Offline Codex protocol fixture used only by the evaluator."""
import json
import os
import sys
from pathlib import Path


def send(value):
    print(json.dumps(value), flush=True)


def notice(method, **params):
    send({"method": method, "params": params})


def main():
    with Path(os.environ["CORE_EVAL_PEER_LOG"]).open("a", encoding="utf-8") as log:
        print("process_started", file=log, flush=True)
        for line in sys.stdin:
            request = json.loads(line)
            method = request["method"]
            print(method, file=log, flush=True)
            if "id" not in request:
                continue
            params = request.get("params", {})
            if method == "initialize":
                result = {}
            elif method == "account/read":
                account = {"type": "chatgpt", "planType": "pro"}
                result = {"account": account if os.environ["CORE_EVAL_SIGNED_IN"] == "1" else None}
            elif method == "account/rateLimits/read":
                result = {"ordinaryUsageAllowed": True, "rateLimits": {}}
            elif method == "model/list":
                result = {"data": [{"model": "gpt-6.2-astra",
                                   "supportedReasoningEfforts": [{"reasoningEffort": "max"}]}]}
            elif method in ("thread/start", "thread/resume"):
                result = {"model": params["model"], "modelProvider": "openai",
                          "reasoningEffort": params["config"]["model_reasoning_effort"],
                          "thread": {"id": "fixture-thread"}}
            elif method == "turn/start":
                result = {"turn": {"id": "fixture-turn"}}
            else:
                send({"id": request["id"], "error": {"code": -32601, "message": method}})
                continue
            send({"id": request["id"], "result": result})
            if method == "turn/start":
                ids = {"threadId": "fixture-thread", "turnId": "fixture-turn"}
                reported = json.loads(os.environ["CORE_EVAL_TOTALS"])
                notice("thread/tokenUsage/updated", **ids,
                       tokenUsage={"total": reported, "last": {"totalTokens": 1}})
                notice("item/completed", **ids, item={"type": "agentMessage", "id": "message",
                                                     "phase": "final_answer", "text": "FINAL: 7"})
                notice("turn/completed", threadId=ids["threadId"],
                       turn={"id": ids["turnId"], "status": "completed", "items": []})


if __name__ == "__main__":
    main()
