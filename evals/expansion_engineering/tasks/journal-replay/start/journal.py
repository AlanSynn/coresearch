import json
from pathlib import Path


def read_events(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line)["event"] for line in path.read_text().splitlines() if line]


def append_event(path, event):
    seq = len(read_events(path)) + 1
    with open(path, "a", encoding="utf-8") as stream:
        print(json.dumps({"seq": seq, "event": event}), file=stream)
    return seq
