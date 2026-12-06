import json
import unittest
from wire import Decoder, encode


def frame(data):
    return len(data).to_bytes(4,"big") + data


class FramingTests(unittest.TestCase):
    def test_exact_unicode_encoding(self):
        data = '{"s":"文🐈\\n","n":4}'.encode("utf-8")
        self.assertEqual(encode({"s":"文🐈\n","n":4}), frame(data))

    def test_all_splits_and_coalescing(self):
        objects = [{"u":"é"}, {}, {"z":[1,True]}]
        raw = b"".join(frame(json.dumps(o,ensure_ascii=False).encode()) for o in objects)
        for offset in range(len(raw)+1):
            d = Decoder(64)
            self.assertEqual(d.feed(raw[:offset])+d.feed(b"")+d.feed(raw[offset:]),objects)
            self.assertIsNone(d.finish())

    def test_exact_limit_and_early_length_fail(self):
        self.assertEqual(Decoder(2).feed(frame(b"{}")), [{}])
        for size in [0,4,2**32-1]:
            d=Decoder(3)
            with self.assertRaises(ValueError):
                d.feed(size.to_bytes(4,"big"))
            with self.assertRaises(ValueError):
                d.feed(b"")

    def test_malformed_permanent(self):
        for p in [b"null",b"[]",b"\xff",b"{",b'{"x":NaN}',b'{"x":Infinity}']:
            with self.subTest(p=p):
                d=Decoder(32)
                with self.assertRaises(ValueError):
                    d.feed(frame(p))
                with self.assertRaises(ValueError):
                    d.finish()

    def test_eof_states(self):
        for suffix in [b'\x00',b'\x00\x00\x00\x05',frame(b'{"x":3}')[:-1]]:
            d=Decoder(32)
            d.feed(suffix)
            with self.assertRaises(ValueError):
                d.finish()
            with self.assertRaises(ValueError):
                d.feed(b"")
        d=Decoder(2)
        d.finish()
        with self.assertRaises(ValueError):
            d.finish()
        with self.assertRaises(ValueError):
            d.feed(frame(b"{}"))

    def test_object_finite_and_limit_validation(self):
        for obj in [[],{"x":[float("nan")]},{"x":float("inf")}]:
            with self.assertRaises(ValueError):
                encode(obj)
        with self.assertRaises(ValueError):
            Decoder(0)
