import json
import os
import shutil
import stat
import tempfile
from contextlib import suppress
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
            yield _parse_record(line, expected), line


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


class _RollbackError(OSError):
    """The namespace could not be restored after a failed directory sync."""


def _publish(path, staged, previous):
    # The staged inode is already synced. Sync its new name as well on POSIX.
    if os.name != "posix":
        os.replace(staged, path)
        return

    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.replace(staged, path)
        try:
            os.fsync(directory)
        except OSError as sync_error:
            try:
                if previous is None:
                    path.unlink()
                else:
                    os.replace(previous, path)
            except OSError as rollback_error:
                detail = "The journal was previously absent." if previous is None else (
                    f"The original journal is retained at {previous}.")
                raise _RollbackError(rollback_error.errno,
                                     f"Directory sync and rollback failed. {detail}") from rollback_error
            try:
                os.fsync(directory)
            except OSError as rollback_sync_error:
                raise OSError(rollback_sync_error.errno,
                              "Prior journal state restored, but its directory sync failed") from sync_error
            raise
    finally:
        # A read-only descriptor close must not turn a commit into a rejection.
        with suppress(OSError):
            os.close(directory)


def append_event(path, event):
    if not isinstance(event, dict):
        raise ValueError("An event must be a JSON object")
    try:
        _check_object_keys(event)
        payload = json.dumps(event, allow_nan=False)
    except (TypeError, RecursionError) as exc:
        raise ValueError("Event cannot be encoded as JSON") from exc

    path = Path(path).resolve()
    work = Path(tempfile.mkdtemp(dir=path.parent))
    retain_backup = False
    try:
        staged = work / "next"
        seq = 1
        with staged.open("xb") as stream:
            for _, line in _committed_records(path):
                stream.write(line)
                seq += 1
            stream.write(f'{{"seq": {seq}, "event": {payload}}}\n'.encode("utf-8"))
            try:
                mode = path.stat().st_mode
            except FileNotFoundError:
                previous = None
            else:
                os.chmod(staged, stat.S_IMODE(mode))
                previous = work / "previous"
                # Keep the original inode available to undo a failed directory sync.
                try:
                    os.link(path, previous)
                except OSError:
                    shutil.copy2(path, previous)
                    with previous.open("rb") as backup:
                        os.fsync(backup.fileno())
            stream.flush()
            os.fsync(stream.fileno())

        _publish(path, staged, previous)
        return seq
    except _RollbackError:
        retain_backup = previous is not None
        raise
    finally:
        if not retain_backup:
            shutil.rmtree(work, ignore_errors=True)
