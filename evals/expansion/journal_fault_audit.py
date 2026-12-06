"""Post hoc fault diagnostic prompted by a live driver, not a primary score change."""
import argparse
import errno
import importlib.util
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tempfile


def child(source, fault):
    spec = importlib.util.spec_from_file_location("candidate_journal", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    original = b'{"seq":1,"event":{"x":1}}\n' + b'\xff'
    event = {"payload": "x" * 200}
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "journal"
        target.write_bytes(original)
        old_limit = resource.getrlimit(resource.RLIMIT_FSIZE)
        old_signal = signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        real_sync = os.fsync
        caught = None
        returned = None
        try:
            if fault == "file_size_limit":
                resource.setrlimit(resource.RLIMIT_FSIZE, (50, old_limit[1]))
            else:
                def reject_sync(_):
                    raise OSError(errno.EIO, "controlled audit fsync failure")
                os.fsync = reject_sync
            try:
                returned = module.append_event(target, event)
            except Exception as exc:
                caught = {"type": type(exc).__name__, "errno": getattr(exc, "errno", None)}
        finally:
            resource.setrlimit(resource.RLIMIT_FSIZE, old_limit)
            signal.signal(signal.SIGXFSZ, old_signal)
            os.fsync = real_sync
        after = target.read_bytes() if target.exists() else None
        try:
            events = module.read_events(target)
            replay_error = None
        except Exception as exc:
            events = None
            replay_error = type(exc).__name__
        retry = None
        if caught:
            try:
                seq = module.append_event(target, event)
                retry = {"sequence": seq, "event_copies": module.read_events(target).count(event)}
            except Exception as exc:
                retry = {"exception": type(exc).__name__}
        print(json.dumps({"fault": fault, "exception": caught, "returned": returned,
                          "original_bytes": len(original), "after_bytes": len(after) if after is not None else None,
                          "bytes_unchanged_on_exception": after == original if caught else None,
                          "new_event_replayable_after_exception": event in events if events is not None and caught else None,
                          "replay_error": replay_error, "retry_after_fault_removed": retry}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--fault", choices=["file_size_limit", "fsync_error"])
    a = p.parse_args()
    if a.fault:
        child(a.source.resolve(), a.fault)
        return
    result = []
    for fault in ["file_size_limit", "fsync_error"]:
        run = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(a.source.resolve()),
                              "--fault", fault], capture_output=True, text=True, timeout=20)
        if run.returncode:
            raise RuntimeError(run.stderr)
        result.append(json.loads(run.stdout))
    print(json.dumps({"primary_score_unchanged": True, "selection": "after driver observed failure",
                      "interpretation": "recoverable injected errors only, not a physical power-loss or crash-safety proof",
                      "cases": result}, indent=2))


if __name__ == "__main__":
    main()
