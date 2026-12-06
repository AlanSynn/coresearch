import json
from pathlib import Path
from blobs import fetch, replace_bytes


def _resolve(root, entries):
    if not isinstance(entries, dict) or any(not isinstance(k, str) or not k for k in entries):
        raise ValueError("invalid manifest")
    return {k: fetch(root, digest) for k, digest in entries.items()}


def publish(root, entries):
    _resolve(root, entries)
    replace_bytes(Path(root) / "current.json", json.dumps(entries).encode("utf-8"))


def load(root):
    try:
        raw = (Path(root) / "current.json").read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ValueError("missing manifest") from exc
    return _resolve(root, json.loads(raw))
