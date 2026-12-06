import importlib.util
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from core import engine, prompts

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("proof_audit", ROOT / "evals/math/proof_audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def receipt(packet, text):
    return {"request_id": packet["id"], "text": text, "source_ref": "fixture/" + packet["id"],
            "model": packet["model"], "effort": packet["effort"], "transport": "session-hosted",
            "route_evidence": "synthetic test", "prompt_sha256": packet["prompt_sha256"], "usage": None}


class ProofAuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.run = Path(temp.name) / "source"
        self.out = Path(temp.name) / "audit"
        self.question = "What is the global upper bound?"
        self.owner = "Only finitely many cases were checked.\nFINAL: 5"
        engine.initialize(self.run, [{"id": "one", "question": self.question}], {"mode": "direct"})
        with closing(engine.connect(self.run)) as db:
            self.original = engine.claim(db)
            engine.submit(db, receipt(self.original, self.owner))
        audit.prepare(self.run, "one", self.out)

    def packet(self, name):
        return audit.read(self.out / (name + ".request.json"))

    def test_readonly_source_independent_inputs_and_conditional_new_call(self):
        audit.prepare(self.run, "one", self.out)
        first, second = self.packet("v1-driver"), self.packet("v2-driver")
        self.assertEqual(first["prompt"], prompts.driver(self.question, "math", self.owner, "v1"))
        self.assertEqual(second["prompt"], prompts.driver(self.question, "math", self.owner, "v2"))
        self.assertEqual(first["parent_receipt_sha256"], second["parent_receipt_sha256"])
        a = receipt(first, "unique first-branch witness.\nACTION: ACCEPT")
        self.assertIsNone(audit.submit(self.out, a)["followup_packet"])
        b = receipt(second, "unique second-branch observation.\nACTION: PROBE")
        follow = audit.submit(self.out, b)["followup_packet"]
        self.assertEqual(audit.submit(self.out, b)["followup_packet"], follow)
        revisit = self.packet("v2-revisit")
        self.assertIn(b["text"], revisit["prompt"])
        self.assertNotIn("first-branch witness", revisit["prompt"])
        self.assertEqual(revisit["model"], self.original["model"])
        audit.submit(self.out, receipt(revisit, "Only a conjecture.\nFINAL: 5"))
        report = audit.status(self.out)
        self.assertEqual((report["counted_source_calls"], report["new_calls_with_receipts"]), (0, 3))
        with closing(engine.connect(self.run)) as db:
            self.assertEqual(engine.status(db)["calls_reserved"], 1)
            self.assertEqual(engine.results(db)[0]["final_text"], self.owner)

    def test_source_and_duplicate_invocations_are_never_counted_as_new(self):
        a = receipt(self.packet("v1-driver"), "ACTION: ACCEPT")
        b = receipt(self.packet("v2-driver"), "ACTION: ACCEPT")
        with self.assertRaisesRegex(ValueError, "historical source"):
            audit.submit(self.out, {**a, "source_ref": "fixture/" + self.original["id"]})
        with self.assertRaisesRegex(ValueError, "prompt_sha256"):
            audit.submit(self.out, {**a, "prompt_sha256": "bad"})
        audit.submit(self.out, a)
        audit.submit(self.out, a)
        with self.assertRaisesRegex(ValueError, "two audit calls"):
            audit.submit(self.out, {**b, "source_ref": a["source_ref"]})
        with self.assertRaisesRegex(ValueError, "conflicting immutable"):
            audit.submit(self.out, {**a, "text": "different"})
        self.assertEqual(audit.status(self.out)["new_calls_with_receipts"], 1)


if __name__ == "__main__":
    unittest.main()
