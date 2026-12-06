import hashlib
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from blobs import put, fetch
from bundles import publish, load


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name) / "run"

    def test_empty_and_round_trip(self):
        publish(self.root,{})
        self.assertEqual(load(str(self.root)),{})
        d=put(self.root,b"\x00\xff")
        self.assertEqual(d,hashlib.sha256(b"\x00\xff").hexdigest())
        publish(str(self.root),{"x":d,"alias":d})
        self.assertEqual(load(self.root),{"x":b"\x00\xff","alias":b"\x00\xff"})

    def test_invalid_publication_preserves_manifest(self):
        d=put(self.root,b"old")
        publish(self.root,{"old":d})
        path=self.root/"current.json"
        before=path.read_bytes()
        for entries in [{"ok":d,"absent":"0"*64},{"":d},{"x":d.upper()},[]]:
            with self.assertRaises(ValueError):
                publish(self.root,entries)
            self.assertEqual(path.read_bytes(),before)

    def test_corruption_and_repair_are_atomic(self):
        d=put(self.root,b"first")
        path=self.root/"blobs"/d
        path.write_bytes(b"bad")
        pin=self.root/"old"
        os.link(path,pin)
        with self.assertRaises(ValueError):
            fetch(self.root,d)
        self.assertEqual(put(self.root,b"first"),d)
        self.assertEqual(fetch(self.root,d),b"first")
        self.assertEqual(pin.read_bytes(),b"bad")

    def test_manifest_replacement(self):
        a,b=(put(self.root,x) for x in [b"a",b"b"])
        publish(self.root,{"x":a})
        pin=self.root/"saved"
        os.link(self.root/"current.json",pin)
        publish(self.root,{"x":b})
        self.assertEqual(json.loads(pin.read_bytes()),{"x":a})
        self.assertEqual(load(self.root),{"x":b"b"})

    def test_load_rechecks_and_normalizes_failures(self):
        with self.assertRaises(ValueError):
            load(self.root)
        d=put(self.root,b"a")
        publish(self.root,{"x":d})
        (self.root/"blobs"/d).unlink()
        with self.assertRaises(ValueError):
            load(self.root)
        for raw in [b"[1]",b"{",b'{"x": 2}',b'{"": ""}']:
            (self.root/"current.json").write_bytes(raw)
            with self.assertRaises(ValueError):
                load(self.root)

    def test_parallel_install_and_no_residue(self):
        with ThreadPoolExecutor(6) as pool:
            ds=list(pool.map(lambda _:put(self.root,b"x"*2048),range(18)))
            list(pool.map(lambda i:publish(self.root,{str(i):ds[i]}),range(18)))
        self.assertEqual(len(set(ds)),1)
        self.assertEqual(list(load(self.root).values()),[b"x"*2048])
        self.assertEqual({str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file()},
                         {"current.json","blobs/"+ds[0]})
