import hashlib
import os
import re
import tempfile
from pathlib import Path


def replace_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        name = out.name
        try:
            out.write(data)
            out.close()
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def put(root, data):
    digest = hashlib.sha256(data).hexdigest()
    path = Path(root) / "blobs" / digest
    replace_bytes(path, data)
    return digest


def fetch(root, digest):
    if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("invalid digest")
    try:
        data = (Path(root) / "blobs" / digest).read_bytes()
    except FileNotFoundError as exc:
        raise ValueError("missing blob") from exc
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("corrupt blob")
    return data
