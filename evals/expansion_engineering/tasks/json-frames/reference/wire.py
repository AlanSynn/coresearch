import json
import math


def encode(obj):
    if not isinstance(obj, dict):
        raise ValueError("object required")
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return len(data).to_bytes(4, "big") + data


def _finite(s):
    value = float(s)
    if not math.isfinite(value):
        raise ValueError("nonfinite number")
    return value


class Decoder:
    def __init__(self, max_size):
        if max_size <= 0:
            raise ValueError("positive size required")
        self.max_size = max_size
        self.buffer = bytearray()
        self.closed = False

    def feed(self, chunk):
        if self.closed:
            raise ValueError("decoder closed")
        self.buffer.extend(chunk)
        result = []
        try:
            while len(self.buffer) >= 4:
                size = int.from_bytes(self.buffer[:4], "big")
                if not 0 < size <= self.max_size:
                    raise ValueError("bad frame length")
                if len(self.buffer) < 4 + size:
                    break
                text = self.buffer[4:4+size].decode("utf-8")
                obj = json.loads(text, parse_constant=_finite, parse_float=_finite)
                if not isinstance(obj, dict):
                    raise ValueError("object required")
                result.append(obj)
                del self.buffer[:4+size]
        except ValueError:
            self.closed = True
            raise
        return result

    def finish(self):
        if self.closed:
            raise ValueError("decoder closed")
        self.closed = True
        if self.buffer:
            raise ValueError("truncated record")
