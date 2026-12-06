"""Regression checks for interim campaign analysis, without model dispatch."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from evals.expansion import aggregate, analyze

ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = ROOT / "evals/expansion/results/20261206"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


class ExpansionAnalysisTests(unittest.TestCase):
    def run_analysis(self, run, kind, snapshot="checkpoint-04", block=None):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "analysis.json"
            args = ["analyze", str(run), "--kind", kind, "--output", str(output)]
            if snapshot:
                args += ["--snapshot", snapshot]
            if block:
                args += ["--block", block]
            with patch.object(sys, "argv", args):
                analyze.main()
            return analyze.read(output)

    def test_checkpoint_engineering_closed_pairs(self):
        run = CHECKPOINT / "runs/engineering12"
        # Use the frozen endpoint grades, not new runs of submitted code.
        expected = {}
        for name in ("b01-analysis", "b02-final-analysis", "b03-final-analysis"):
            for row in analyze.read(run / "grades" / (name + ".json"))["rows"]:
                for arm, grade in row["arms"].items():
                    expected[(row["id"], grade["response_sha256"])] = grade

        def archived_grade(kind, item, observation):
            self.assertIsNotNone(observation)
            return dict(expected[(item, observation[2]["response_sha256"])])

        with patch.object(analyze, "grade_case", side_effect=archived_grade) as grade:
            result = self.run_analysis(run, "engineering")
        self.assertEqual(grade.call_count, 18)
        self.assertEqual(result["phases"], {"closed": 9, "in_progress": 3})
        self.assertEqual(result["paired"], {"both": 9})
        self.assertEqual(result["verification_pending_pairs"], 0)
        for row in result["rows"]:
            if row["phase"] != "closed":
                for arm in row["arms"].values():
                    self.assertIsNone(arm["accepted"])
                    self.assertNotEqual(arm["status"], "no_in_budget_owner_submission")

    def test_checkpoint_math_keeps_deadline_failures_and_budget_closed_active_rows(self):
        run = CHECKPOINT / "runs/math49"
        result = self.run_analysis(run, "math")
        self.assertEqual(result["phases"], {"closed": 12, "in_progress": 4, "registered_unattempted": 33})
        self.assertEqual(result["paired"], {"both": 6, "neither": 3, "direct_only": 1, "core_only": 2})
        rows = {row["id"]: row for row in result["rows"]}
        for item in ("test-10", "supp-24", "test-11"):
            self.assertEqual(rows[item]["phase"], "closed")
            outcome = rows[item]["arms"]["direct"]
            self.assertIs(outcome["accepted"], False)
            self.assertEqual(outcome["status"], "no_in_budget_owner_submission")
            self.assertEqual(outcome["engine_state"], "failed")
        self.assertEqual(rows["test-10"]["arms"]["core"]["engine_state"], "active")
        self.assertEqual(rows["test-10"]["arms"]["core"]["phase"], "closed")
        self.assertIs(rows["test-11"]["arms"]["core"]["accepted"], True)

    def test_checkpoint_erdos_deferred_are_not_failures(self):
        run = CHECKPOINT / "runs/erdos68"
        result = self.run_analysis(run, "erdos")
        self.assertEqual(result["phases"], {"closed": 8, "registered_deferred_unattempted": 60})
        self.assertEqual(result["paired"], {"neither": 8})
        for row in result["rows"]:
            if row["phase"] == "registered_deferred_unattempted":
                for outcome in row["arms"].values():
                    self.assertIsNone(outcome["accepted"])
                    self.assertEqual(outcome["status"], row["phase"])

    def test_snapshot_cutoff_and_provisional_owner(self):
        run = CHECKPOINT / "runs/engineering12"
        result = self.run_analysis(run, "engineering", snapshot="checkpoint-04", block="b04")
        self.assertEqual(result["paired"], {})
        self.assertEqual(result["phases"], {"in_progress": 3})
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            plan = {"direct_only": False, "blocks": [{"id": "b01", "items": ["item"]}]}
            write(base / "plan.json", plan)
            snap = base / "snapshots/old"
            stages = {"b01-direct": "sealed", "b01-owner": "sealed",
                      "b01-driver": "host_dispatch_marked", "b01-revisit": "unreserved"}
            write(snap / "summary.json", {"plan_sha256": analyze.digest((base / "plan.json").read_bytes()),
                                          "packets": [{"id": k, "stage": v} for k, v in stages.items()]})
            # Later revisit must not replace the owner in an older snapshot.
            for role in ("direct", "owner", "revisit"):
                record = base / "records" / ("b01-" + role)
                response = record / "observations" / "answer.txt"
                response.parent.mkdir(parents=True)
                response.write_text(role)
                write(record / "seal.json", {"items": {"item": {"reason": None, "response_file": "answer.txt",
                       "response_sha256": analyze.digest(response.read_bytes())}}})
            write(base / "records/b01-driver/empty.json", {})
            archived = analyze.packet_stages(base, plan, snap)
            self.assertEqual(analyze.execution_phase("b01", analyze.ARM_ROLES["core"], archived), "in_progress")
            self.assertEqual(analyze.latest_owner(base, plan, "item", "core", archived)[0], "owner")
            live = analyze.packet_stages(base, plan)
            self.assertEqual(analyze.execution_phase("b01", analyze.ARM_ROLES["core"], live), "closed")
            self.assertEqual(analyze.latest_owner(base, plan, "item", "core", live)[0], "revisit")

    def test_pending_verification_is_not_neither(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            candidate = {"Submission/Spec.lean": {"sha256": "example"}}
            obs = ("owner", {"source_ref": "test"}, {"response_sha256": "example",
                   "artifacts": [{"file": "candidate.json"}]}, base, "FINAL: PROOF")
            with patch.object(analyze, "candidate_files", return_value=(candidate, None)):
                pending = analyze.grade_case("erdos", "item", obs)
            self.assertEqual(pending["status"], "requires_comparator")
            self.assertIsNone(pending["accepted"])
            failure = analyze.grade_case("erdos", "item", None)
            self.assertIs(failure["accepted"], False)
            self.assertEqual(aggregate.pair_outcome({"direct": failure, "core": pending}), "verification_pending")
            self.assertEqual(aggregate.pair_outcome({"direct": failure, "core": {**pending, "accepted": False}}),
                             "verification_pending")
            self.assertEqual(aggregate.pair_outcome({"direct": failure, "core": failure}), "neither")

    def test_aggregate_legacy_pending_and_closed_reporting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "erdos68"
            plan = {"items": {"proof": {}, "unfinished": {}}, "blocks": [
                {"id": "b01", "items": ["proof"]}, {"id": "b02", "items": ["unfinished"]}]}
            write(run / "plan.json", plan)
            for role in ("direct", "owner"):
                write(run / "records" / ("b01-" + role) / "seal.json", {"observed_occupancy_seconds": 1})
            for role in ("driver", "revisit"):
                write(run / "records" / ("b01-" + role) / "empty.json", {})
            write(run / "records/b02-owner/start.json", {})
            grade_path = run / "grades/b01-analysis.json"
            write(grade_path, {"plan_sha256": aggregate.sha(run / "plan.json"), "rows": [
                {"id": "proof", "arms": {"direct": {"accepted": False, "status": "no_complete_submission"},
                                        "core": {"accepted": False, "status": "requires_comparator"}}}]})
            original = grade_path.read_bytes()
            output = root / "aggregate.json"
            with patch.object(aggregate, "COHORTS", ["erdos68"]), patch.object(
                    sys, "argv", ["aggregate", str(root), "--output", str(output)]):
                aggregate.main()
            result = aggregate.read(output)
            cohort = result["cohorts"]["erdos68"]
            self.assertEqual(cohort["closed_pair_discordances"], {})
            self.assertEqual(cohort["verification_pending_pairs"], 1)
            self.assertEqual(cohort["phases"], {"closed": 1, "in_progress": 1})
            self.assertIsNone(result["rows"][0]["arms"]["core"]["accepted"])
            self.assertIsNone(result["rows"][1]["arms"]["direct"]["accepted"])
            self.assertEqual(grade_path.read_bytes(), original)

    def test_direct_only_and_partial_core(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "run"
            plan = {"direct_only": False, "configs": {"direct": {}, "adaptive": {}},
                    "items": {"item": {"review": "adaptive"}},
                    "blocks": [{"id": "b01", "items": ["item"]}]}
            snapshot = run / "snapshots/checkpoint-04"
            for arm in ("direct", "core"):
                write(snapshot / (arm + ".json"), [{"id": "item", "state": "complete" if arm == "direct" else "active",
                                                      "reason": None, "review_stratum": "adaptive"}])
            for role in ("direct", "owner"):
                record = run / "records" / ("b01-" + role)
                answer = record / "observations/answer.txt"
                answer.parent.mkdir(parents=True)
                answer.write_text("FINAL: 1")
                write(record / "seal.json", {"source_ref": role, "items": {"item": {"reason": None,
                       "response_file": "answer.txt", "response_sha256": analyze.digest(answer.read_bytes())}}})
            stages = {"b01-direct": "sealed", "b01-owner": "sealed",
                      "b01-driver": "host_dispatch_marked", "b01-revisit": "unreserved"}

            def save_plan():
                write(run / "plan.json", plan)
                write(snapshot / "summary.json", {"plan_sha256": analyze.digest((run / "plan.json").read_bytes()),
                                                  "packets": [{"id": k, "stage": v} for k, v in stages.items()]})

            save_plan()
            with patch.object(analyze, "grade_response", return_value="correct_integer"):
                result = self.run_analysis(run, "math")
                self.assertEqual(result["paired"], {})
                self.assertEqual(result["phases"], {"in_progress": 1})
                direct, core = (result["rows"][0]["arms"][a] for a in ("direct", "core"))
                self.assertIs(direct["accepted"], True)
                self.assertIsNone(core["accepted"])
                self.assertIs(core["provisional"]["accepted"], True)
                # Same direct packet, separate direct-only diagnostic protocol.
                plan["direct_only"] = True
                plan["configs"] = {"direct": {}}
                (snapshot / "core.json").unlink()
                save_plan()
                result = self.run_analysis(run, "math")
                self.assertEqual(result["paired"], {})
                self.assertEqual(result["phases"], {"closed": 1})
                self.assertIs(result["rows"][0]["arms"]["direct"]["accepted"], True)

    def test_checkpoint_aggregate_compatibility(self):
        original = analyze.read(CHECKPOINT / "aggregate-checkpoint-04.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for cohort in aggregate.COHORTS:
                (root / cohort).symlink_to(CHECKPOINT / "runs" / cohort, target_is_directory=True)
            (root / "deferred-primary.json").symlink_to(CHECKPOINT / "deferred-primary.json")
            output = root / "aggregate.json"
            with patch.object(sys, "argv", ["aggregate", str(root), "--output", str(output)]):
                aggregate.main()
            replay = aggregate.read(output)
        self.assertEqual(replay["registry_tasks"], 185)
        self.assertEqual(replay["task_phases"]["closed"], 46)
        self.assertEqual(replay["task_phases"]["registered_deferred_unattempted"], 60)
        for cohort in aggregate.COHORTS:
            with self.subTest(cohort=cohort):
                for field in ("closed_outcomes", "closed_pair_discordances"):
                    self.assertEqual(replay["cohorts"][cohort][field], original["cohorts"][cohort][field])
                self.assertEqual(replay["cohorts"][cohort]["verification_pending_pairs"], 0)


if __name__ == "__main__":
    unittest.main()
