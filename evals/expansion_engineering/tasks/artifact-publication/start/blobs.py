import hashlib
from pathlib import Path


def put(root, data):
    digest = hashlib.sha256(data).hexdigest()
    path = Path(root) / "blobs" / digest
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(data)
    return digest


def fetch(root, digest):
    return (Path(root) / "blobs" / digest).read_bytes()
