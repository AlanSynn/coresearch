import json
import os
from pathlib import Path


def _prefix(path):
    try:
        raw = Path(path).read_bytes()
    except FileNotFoundError:
        raw = b""
    cut = raw.rfind(b"\n") + 1
    events = []
    for line in raw[:cut].split(b"\n")[:-1]:
        record = json.loads(line.decode("utf-8"))
        if (not isinstance(record, dict) or set(record) != {"seq", "event"}
                or type(record["seq"]) is not int or record["seq"] != len(events) + 1
                or not isinstance(record["event"], dict)):
            raise ValueError("invalid committed journal record")
        events.append(record["event"])
    return cut, events


def read_events(path):
    return _prefix(path)[1]


def append_event(path, event):
    if not isinstance(event, dict):
        raise ValueError("event must be an object")
    cut, history = _prefix(path)
    seq = len(history) + 1
    try:
        encoded = json.dumps({"seq": seq, "event": event}, allow_nan=False).encode() + b"\n"
    except (ValueError, TypeError) as exc:
        raise ValueError("invalid event") from exc
    with open(path, "a+b") as stream:
        stream.truncate(cut)
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    return seq
