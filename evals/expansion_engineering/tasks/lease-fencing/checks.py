import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from leases import claim, renew, finish


class LeaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name) / "db"

    def test_busy_including_same_owner(self):
        self.assertEqual(claim(self.p, "j", "a", 10, 5), 1)
        self.assertIsNone(claim(self.p, "j", "a", 12, 10))
        self.assertIsNone(claim(self.p, "j", "b", 14, 10))

    def test_aba_and_boundary(self):
        self.assertEqual(claim(self.p, "j", "a", 0, 3), 1)
        self.assertFalse(finish(self.p, "j", "a", 1, 3))
        self.assertEqual(claim(self.p, "j", "a", 3, 3), 2)
        self.assertFalse(renew(self.p, "j", "a", 1, 4, 7))
        self.assertFalse(finish(self.p, "j", "a", 1, 4))
        self.assertTrue(finish(self.p, "j", "a", 2, 4))

    def test_renew_and_terminal(self):
        claim(self.p, "j", "a", 3, 5)
        self.assertFalse(renew(self.p, "j", "b", 1, 6, 10))
        self.assertTrue(renew(self.p, "j", "a", 1, 7, 8))
        self.assertIsNone(claim(self.p, "j", "b", 14, 2))
        self.assertTrue(finish(self.p, "j", "a", 1, 14))
        self.assertFalse(finish(self.p, "j", "a", 1, 14))
        self.assertIsNone(claim(self.p, "j", "b", 1000, 3))

    def test_bad_ttl_no_mutation(self):
        for ttl in [0, -1]:
            with self.assertRaises(ValueError):
                claim(self.p, "j", "w", 3, ttl)
        self.assertEqual(claim(self.p, "j", "w", 3, 2), 1)
        with self.assertRaises(ValueError):
            renew(self.p, "j", "w", 1, 4, 0)
        self.assertEqual(claim(self.p, "j", "x", 5, 3), 2)

    def test_missing_or_expired(self):
        self.assertFalse(finish(self.p, "j", "w", 1, 8))
        self.assertFalse(renew(self.p, "j", "w", 1, 8, 4))
        claim(self.p, "j", "w", 8, 2)
        self.assertFalse(renew(self.p, "j", "w", 1, 10, 8))

    def test_parallel_claim_rounds(self):
        claim(self.p, "j", "setup", 0, 1)
        for tick in [1, 2, 3]:
            barrier = threading.Barrier(6)
            def acquire(i):
                barrier.wait(timeout=6)
                return claim(self.p, "j", str(i), tick, 1)
            with ThreadPoolExecutor(6) as pool:
                answers = list(pool.map(acquire, range(6)))
            self.assertEqual([x for x in answers if x is not None], [tick + 1])
