import json


def encode(obj):
    payload = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return len(payload).to_bytes(4, "big") + payload.encode()


class Decoder:
    def __init__(self, max_size):
        self.max_size = max_size
        self.buffer = b""

    def feed(self, chunk):
        self.buffer += chunk
        if len(self.buffer) < 4:
            return []
        size = int.from_bytes(self.buffer[:4], "big")
        if len(self.buffer) < 4 + size:
            return []
        raw, self.buffer = self.buffer[4:4+size], self.buffer[4+size:]
        return [json.loads(raw)]

    def finish(self):
        return None
