import json
import os
from pathlib import Path


def _invalid_constant(value):
    raise ValueError(f"Invalid JSON number: {value}")


def _decode_event(line, seq):
    member_count = 0

    def as_object(pairs):
        nonlocal member_count
        # The decoder builds the outermost object last. Count its raw members
        # before constructing the dict so duplicate envelope keys are visible.
        member_count = len(pairs)
        return dict(pairs)

    record = json.loads(
        line.decode("utf-8"), object_pairs_hook=as_object, parse_constant=_invalid_constant
    )
    if (
        not isinstance(record, dict)
        or member_count != 2
        or record.keys() != {"seq", "event"}
        or type(record["seq"]) is not int
        or record["seq"] != seq
        or not isinstance(record["event"], dict)
    ):
        raise ValueError(f"Invalid journal record at sequence {seq}")
    return record["event"]


def _check_member_names(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                raise ValueError("JSON object keys must be strings")
            _check_member_names(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            _check_member_names(child)


def _committed_records(path):
    """Yield the end offset and event for each validated, complete record."""
    try:
        stream = Path(path).open("rb")
    except FileNotFoundError:
        return

    with stream:
        end = 0
        for seq, line in enumerate(stream, 1):
            if not line.endswith(b"\n"):
                break
            event = _decode_event(line, seq)
            end += len(line)
            yield end, event


def read_events(path):
    return [event for _, event in _committed_records(path)]


def append_event(path, event):
    if not isinstance(event, dict):
        raise ValueError("An event must be a JSON object")

    end = 0
    seq = 1
    for end, _ in _committed_records(path):
        seq += 1

    try:
        data = json.dumps({"seq": seq, "event": event}, allow_nan=False)
        _check_member_names(event)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("Event cannot be encoded as JSON") from exc
    record = (data + "\n").encode("utf-8")
    with Path(path).open("ab") as stream:
        stream.truncate(end)
        stream.write(record)
        stream.flush()
        os.fsync(stream.fileno())
    return seq
