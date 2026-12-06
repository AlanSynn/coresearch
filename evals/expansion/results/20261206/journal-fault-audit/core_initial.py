import json
import os
from pathlib import Path


def _invalid_constant(value):
    raise ValueError(f"Invalid JSON number {value}")


def _parse_record(line, expected):
    member_count = 0

    def as_object(pairs):
        nonlocal member_count
        # Nested objects are built first. The last count is for the envelope.
        member_count = len(pairs)
        return dict(pairs)

    try:
        record = json.loads(line.decode("utf-8"), object_pairs_hook=as_object,
                            parse_constant=_invalid_constant)
    except RecursionError as exc:
        raise ValueError(f"Record at sequence {expected} is too deeply nested") from exc
    if (not isinstance(record, dict) or member_count != 2
            or record.keys() != {"seq", "event"}):
        raise ValueError(f"Invalid record fields at sequence {expected}")
    if type(record["seq"]) is not int or record["seq"] != expected:
        raise ValueError(f"Expected sequence {expected}")
    if not isinstance(record["event"], dict):
        raise ValueError(f"Invalid event at sequence {expected}")
    return record["event"]


def _committed_records(path):
    try:
        stream = Path(path).open("rb")
    except FileNotFoundError:
        return

    with stream:
        for expected, line in enumerate(stream, 1):
            if not line.endswith(b"\n"):
                break
            yield _parse_record(line, expected), len(line)


def read_events(path):
    return [event for event, _ in _committed_records(path)]


def _check_object_keys(value):
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("JSON object keys must be strings")
        children = value.values()
    elif isinstance(value, (list, tuple)):
        children = value
    else:
        return
    for child in children:
        _check_object_keys(child)


def append_event(path, event):
    if not isinstance(event, dict):
        raise ValueError("An event must be a JSON object")

    seq = 1
    committed_end = 0
    for _, size in _committed_records(path):
        seq += 1
        committed_end += size

    try:
        _check_object_keys(event)
        line = json.dumps({"seq": seq, "event": event}, allow_nan=False)
    except (TypeError, RecursionError) as exc:
        raise ValueError("Event cannot be encoded as JSON") from exc
    data = (line + "\n").encode("utf-8")

    with Path(path).open("ab") as stream:
        stream.truncate(committed_end)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return seq
