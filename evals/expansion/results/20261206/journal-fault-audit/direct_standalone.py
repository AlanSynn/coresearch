import json
import os


def _reject_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def _decode_record(line, expected_seq):
    member_count = 0

    def make_object(pairs):
        # The outer object is decoded last. Count its members before dict
        # construction can hide a repeated sequence or event field.
        nonlocal member_count
        member_count = len(pairs)
        return dict(pairs)

    try:
        record = json.loads(
            line.decode("utf-8"),
            object_pairs_hook=make_object,
            parse_constant=_reject_constant,
        )
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"invalid JSON in record {expected_seq}") from exc
    if (
        not isinstance(record, dict)
        or member_count != 2
        or record.keys() != {"seq", "event"}
    ):
        raise ValueError(f"record {expected_seq} must contain exactly seq and event")
    if type(record["seq"]) is not int or record["seq"] != expected_seq:
        raise ValueError(f"expected sequence {expected_seq}")
    if not isinstance(record["event"], dict):
        raise ValueError(f"event in record {expected_seq} must be an object")
    return record["event"]


def _committed_events(stream):
    end = 0
    for seq, line in enumerate(stream, start=1):
        if not line.endswith(b"\n"):
            break
        event = _decode_record(line, seq)
        end += len(line)
        yield end, event


def read_events(path):
    try:
        stream = open(path, "rb")
    except FileNotFoundError:
        return []
    with stream:
        return [event for _, event in _committed_events(stream)]


def _replace_tail(stream, end, data):
    stream.seek(end)
    stream.truncate()
    stream.write(data)
    stream.flush()


def _append_to_stream(stream, payload):
    seq = 1
    end = 0
    for end, _ in _committed_events(stream):
        seq += 1
    record = f'{{"seq": {seq}, "event": {payload}}}\n'.encode("utf-8")
    stream.seek(end)
    old_tail = stream.read()
    try:
        _replace_tail(stream, end, record)
        os.fsync(stream.fileno())
    except OSError:
        _replace_tail(stream, end, old_tail)
        os.fsync(stream.fileno())
        raise
    return seq


def append_event(path, event):
    if not isinstance(event, dict):
        raise ValueError("event must be a JSON object")
    try:
        payload = json.dumps(event, allow_nan=False)
        # The encoder silently coerces non-string keys and tuples.
        if json.loads(payload) != event:
            raise ValueError("event must contain only JSON values and string keys")
    except (TypeError, RecursionError) as exc:
        raise ValueError("event must be a JSON object") from exc

    created = False
    try:
        stream = open(path, "r+b")
    except FileNotFoundError:
        if os.path.islink(path):
            path = os.path.realpath(path)
        stream = open(path, "x+b")
        created = True
    try:
        with stream:
            return _append_to_stream(stream, payload)
    except OSError:
        if created:
            os.unlink(path)
        raise
