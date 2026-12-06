import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from journal import append_event, read_events


class JournalTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.p = Path(d.name) / "journal"
        self.first = b'{ "seq" : 1, "event" : {"x": 1} }\n'

    def test_initial_and_appends(self):
        self.assertEqual(read_events(self.p), [])
        self.assertEqual(append_event(str(self.p), {"x": 1}), 1)
        self.assertEqual(append_event(self.p, {"text": "Ω\nz"}), 2)
        self.assertEqual(read_events(self.p), [{"x": 1}, {"text": "Ω\nz"}])

    def test_valid_uncommitted_tail(self):
        self.p.write_bytes(self.first + b'{"seq":2,"event":{}}')
        self.assertEqual(read_events(self.p), [{"x": 1}])

    def test_repair_preserves_prefix(self):
        self.p.write_bytes(self.first + b'\xff torn')
        self.assertEqual(append_event(self.p, {"done": True}), 2)
        self.assertTrue(self.p.read_bytes().startswith(self.first))
        self.assertEqual(read_events(self.p), [{"x": 1}, {"done": True}])

    def test_bad_committed_records(self):
        for line in [b'', b'{', b'\xff', b'{}', b'[]', b'{"seq":true,"event":{}}',
                     b'{"seq":1,"event":1}', b'{"seq":1,"event":{},"extra":0}',
                     b'{"seq":2,"event":{}}', self.first + b'{"seq":1,"event":{}}']:
            with self.subTest(line=line):
                self.p.write_bytes(line + b'\n')
                with self.assertRaises(ValueError):
                    read_events(self.p)

    def test_reject_without_changes(self):
        for content, event in [(self.first + b'bad\n', {}), (self.first + b'torn', []),
                               (self.first + b'torn', {"bad": object()})]:
            with self.subTest(content=content, event=event):
                self.p.write_bytes(content)
                with self.assertRaises(ValueError):
                    append_event(self.p, event)
                self.assertEqual(self.p.read_bytes(), content)

    def test_syncs_committed_record(self):
        with patch("os.fsync", wraps=os.fsync) as sync:
            append_event(self.p, {})
        self.assertGreaterEqual(sync.call_count, 1)
