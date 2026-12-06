# Publish verified artifact bundles

A work directory contains blobs/<lowercase SHA-256 hex digest> and a current.json manifest mapping logical names to digests. In blobs.py, put(root, data) stores bytes and returns their digest. A repeat put must repair an existing corrupt blob. fetch(root, digest) returns verified bytes or raises ValueError for missing, malformed, or mismatched digests. Digests must be 64 lowercase ASCII hex characters.

In bundles.py, publish(root, entries) fully validates every referenced blob before replacing current.json. Rejected publication must preserve the previous manifest bytes exactly. Successful manifest replacement must be atomic for independent readers and must replace the existing directory entry (a pre-existing hard link to the old manifest must keep the old bytes). Blob installation and repairs must likewise publish completed bytes by atomic replacement. Independent writers must use separate temporary files and leave no temporary files after successful writes. An empty manifest is valid even in a new root.

load(root) returns a dict mapping every logical name to its freshly verified bytes. Missing manifest, invalid JSON or manifest shape, and missing, malformed, or corrupt blob references raise ValueError. Logical names are nonempty strings. Public functions accept string or pathlib.Path roots. All operations are local.
