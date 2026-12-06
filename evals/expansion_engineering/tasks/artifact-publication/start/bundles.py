import json
from pathlib import Path
from blobs import fetch


def publish(root, entries):
    path = Path(root) / "current.json"
    path.write_text(json.dumps(entries))
    for digest in entries.values():
        fetch(root, digest)


def load(root):
    data = json.loads((Path(root) / "current.json").read_text())
    return {key: fetch(root, value) for key,value in data.items()}
