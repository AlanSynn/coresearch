"""Research transitions, cost boundaries and session-hosted receipts without live accounts."""
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from core import engine, prompts


class CoreTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)

    def run_db(self, name="run", questions=None, **cfg):
        directory = self.base / name
        engine.initialize(directory, questions or [{"id": "a", "question": "What is the integer?"}], cfg)
        db = engine.connect(directory)
        self.addCleanup(db.close)
        return db

    def receipt(self, request, text):
        return {"request_id": request["id"], "text": text, "model": request["model"],
                "effort": request["effort"], "transport": "session-hosted",
                "source_ref": "test/" + request["id"], "route_evidence": "Synthetic unit fixture", "usage": None}

    def test_solo_and_native_have_identical_tools_and_prompt(self):
        direct = engine.claim(self.run_db("native", mode="direct"))
        solo = engine.claim(self.run_db("solo", mode="research", max_probes=0))
        self.assertEqual(direct["prompt_sha256"], solo["prompt_sha256"])
        self.assertEqual(direct["model"], solo["model"])
        self.assertIn("offline Python", direct["prompt"])
        self.assertIn("decimal numeral", direct["prompt"])

    def test_scientific_revision_remains_with_owner_and_preserves_evidence(self):
        db = self.run_db()
        draft = engine.claim(db)
        wrong = self.receipt(draft, "My candidate includes zero.\nCHECK: Is zero allowed?\nFINAL: 4")
        self.assertEqual(engine.submit(db, wrong), "accepted")
        self.assertEqual(engine.submit(db, wrong), "duplicate")
        self.assertIsNone(engine.claim(db, role="owner"))
        driver = engine.claim(db)
        self.assertEqual(driver["model"], "gpt-6.2-sol")
        self.assertIn(wrong["text"], driver["prompt"])
        finding = "The lower bound is positive. Enumerating gives three cases.\nACTION: PROBE"
        engine.submit(db, self.receipt(driver, finding))
        revisit = engine.claim(db)
        self.assertEqual(revisit["model"], draft["model"])
        self.assertIn(wrong["text"], revisit["prompt"])
        self.assertIn(finding, revisit["prompt"])
        engine.submit(db, self.receipt(revisit, "The positive cases are 1, 2 and 3.\nFINAL: 3"))
        result = engine.results(db, traces=True)[0]
        self.assertEqual((result["initial_answer"], result["answer"]), ("4", "3"))
        self.assertEqual(engine.status(db)["state"], "finished")
        self.assertEqual(len(result["calls"]), 3)
        self.assertIsNone(engine.claim(db))

    def test_default_owner_closes_without_driver_and_accepted_critique_cannot_replace_answer(self):
        for review, expected_calls in [("adaptive", 1), ("commitment", 2)]:
            db = self.run_db(review, review=review)
            engine.submit(db, self.receipt(engine.claim(db), "Proof.\nFINAL: 7"))
            if review == "commitment":
                engine.submit(db, self.receipt(engine.claim(db), "A second wording.\nFINAL: 99\nACTION: ACCEPT"))
            self.assertEqual(engine.results(db)[0]["answer"], "7")
            self.assertEqual(engine.status(db)["calls_reserved"], expected_calls)

    def test_wrong_route_duplicate_conflict_and_historical_after_stop(self):
        db = self.run_db()
        req = engine.claim(db)
        result = self.receipt(req, "FINAL: 2")
        with self.assertRaisesRegex(engine.EpisodeError, "route differs"):
            engine.submit(db, {**result, "model": "another"})
        with self.assertRaisesRegex(engine.EpisodeError, "digest"):
            engine.submit(db, {**result, "prompt_sha256": "other"})
        engine.control(db, "pause")
        self.assertIsNone(engine.claim(db))
        engine.control(db, "resume")
        engine.control(db, "stop")
        self.assertEqual(engine.submit(db, result), "historical")
        self.assertIsNone(engine.results(db)[0]["answer"])
        with self.assertRaisesRegex(engine.EpisodeError, "different response"):
            engine.submit(db, {**result, "text": "FINAL: 3"})
        with self.assertRaisesRegex(engine.EpisodeError, "stopped"):
            engine.control(db, "resume")

    def test_independent_work_while_unknown_effect_remains_reserved(self):
        db = self.run_db(questions=[{"id": "a", "question": "A?"}, {"id": "b", "question": "B?"}])
        old = engine.claim(db)
        engine.attach(db, old["id"], {"thread_id": "t", "turn_id": None})
        engine.attach(db, old["id"], {"thread_id": "t", "turn_id": "u"})
        with self.assertRaisesRegex(engine.EpisodeError, "conflicting"):
            engine.attach(db, old["id"], {"turn_id": "v"})
        engine.failure(db, old["id"], "lost terminal event", uncertain=True)
        other = engine.claim(db)
        self.assertEqual(other["item_id"], "b")
        engine.submit(db, self.receipt(other, "FINAL: 2"))
        self.assertEqual(engine.status(db)["state"], "blocked")
        engine.submit(db, self.receipt(old, "FINAL: 1"))
        self.assertEqual(engine.status(db)["state"], "finished")
        self.assertEqual(engine.status(db)["calls_reserved"], 2)

    def test_reopen_and_parallel_claim_do_not_dispatch_twice(self):
        self.run_db()
        directory = self.base / "run"

        def claim_from_another_connection(_):
            with closing(engine.connect(directory)) as db:
                return engine.claim(db)

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(claim_from_another_connection, range(4)))
        self.assertEqual(sum(req is not None for req in results), 1)

    def test_budget_is_admission_limit_and_cannot_confirm_unfinished_case(self):
        db = self.run_db(max_calls=1, review="commitment")
        engine.submit(db, self.receipt(engine.claim(db), "FINAL: 1"))
        self.assertIsNone(engine.claim(db))
        self.assertEqual(engine.status(db)["state"], "budget_exhausted")
        record = engine.results(db)[0]
        self.assertEqual(record["initial_answer"], "1")
        self.assertIsNone(record["answer"])

    def test_invalid_input_can_never_put_gold_into_a_request(self):
        with self.assertRaisesRegex(engine.EpisodeError, "keep grading keys separate"):
            self.run_db(questions=[{"id": "a", "question": "Q", "answer": "42"}])
        self.assertFalse((self.base / "run").exists())

    def test_final_is_last_physical_line_with_prefix(self):
        self.assertIsNone(prompts.final_line("FINAL:\n7"))
        self.assertIsNone(prompts.final_line("FINAL: 5\nFINAL: "))
        self.assertEqual(prompts.final_line("FINAL: 2\nFINAL: -7\nCHECK: sign"), "-7")
        self.assertIsNone(prompts.requested_check("CHECK: None."))
        self.assertEqual(prompts.driver_action("ACTION: ACCEPT\nACTION: PROBE"), "PROBE")


if __name__ == "__main__":
    unittest.main()
