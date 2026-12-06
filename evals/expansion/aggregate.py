"""Aggregate only closed primary comparisons; retain unattempted registry rows."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

COHORTS = ["math49", "cert8", "engineering12", "erdos68", "codejam48"]
ENDPOINTS = {"math49": "strict_integer_agreement_not_verified_proof", "cert8": "exact_certificate",
             "engineering12": "frozen_behavior_checks", "erdos68": "independent_complete_target",
             "codejam48": "all_official_secret_groups"}


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pair_outcome(arms):
    """Classify a closed comparison; pending verification is not a rejection."""
    outcomes = [arms[a] for a in ('direct', 'core')]
    # Historical immutable grades encoded requires_comparator as false.
    if any(o['status'] == 'requires_comparator' for o in outcomes):
        return 'verification_pending'
    d, c = (o['accepted'] for o in outcomes)
    if type(d) is not bool or type(c) is not bool:
        raise ValueError('closed pair lacks determinate grades')
    return 'both' if d and c else 'direct_only' if d else 'core_only' if c else 'neither'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root
    output = {"at": datetime.now(timezone.utc).isoformat(), "cohorts": {}, "rows": [],
              "provider_tokens": None, "model_internal_rounds": None,
              "policy": "No pooled accuracy; pending and unattempted acceptance is null, never false."}
    deferred_path = root / "deferred-primary.json"
    deferred = {(r["protocol"], r["id"]) for r in read(deferred_path)["rows"]} if deferred_path.exists() else set()
    for name in COHORTS:
        run = root / name
        plan = read(run / "plan.json")
        phases = Counter()
        statuses = {arm: Counter() for arm in ["direct", "core"]}
        paired = Counter()
        host = Counter()
        occupancy = {"direct": 0.0, "core": 0.0}
        for block in plan["blocks"]:
            records = {role: run / "records" / (block["id"] + "-" + role)
                       for role in ["direct", "owner", "driver", "revisit"]}
            closed = all((r / "seal.json").exists() or (r / "empty.json").exists() for r in records.values())
            started = any((r / "start.json").exists() for r in records.values())
            for role, r in records.items():
                if (r / "start.json").exists():
                    host["started"] += 1
                if (r / "seal.json").exists():
                    host["sealed"] += 1
                    value = read(r / "seal.json")["observed_occupancy_seconds"]
                    arm = "direct" if role == "direct" else "core"
                    if value is None or occupancy[arm] is None:
                        occupancy[arm] = None
                    else:
                        occupancy[arm] += value
            grade = None
            if closed:
                candidates = [run / "grades" / (block["id"] + suffix)
                              for suffix in ["-final-analysis.json", "-analysis.json"]]
                source = next((p for p in candidates if p.exists()), None)
                if source is None:
                    raise ValueError(f"closed block lacks final grading: {name}/{block['id']}")
                grade = read(source)
                if grade["plan_sha256"] != sha(run / "plan.json"):
                    raise ValueError("grade belongs to another plan")
                grade_rows = {r["id"]: r for r in grade["rows"]}
            for item in block["items"]:
                phase = "closed" if closed else "in_progress" if started else "registered_unattempted"
                if (name, item) in deferred:
                    if started:
                        raise ValueError("deferred primary item was dispatched without a new status decision")
                    phase = "registered_deferred_unattempted"
                phases[phase] += 1
                row = {"cohort": name, "id": item, "block": block["id"], "phase": phase,
                       "endpoint": ENDPOINTS[name], "arms": {a: {"accepted": None} for a in statuses}}
                if closed:
                    grade_row = grade_rows[item]
                    if grade_row.get("phase", "closed") != "closed":
                        raise ValueError(f"closed block has an interim grade: {name}/{item}")
                    row["arms"] = {arm: dict(outcome) for arm, outcome in grade_row["arms"].items()}
                    for outcome in row["arms"].values():
                        if outcome["status"] == "requires_comparator":
                            outcome["accepted"] = None
                    row["grade_file"] = str(source.relative_to(root))
                    row["grade_sha256"] = sha(source)
                    for arm, outcome in row["arms"].items():
                        statuses[arm][outcome["status"]] += 1
                    paired[pair_outcome(row["arms"])] += 1
                output["rows"].append(row)
        pending_verification = paired.pop("verification_pending", 0)
        output["cohorts"][name] = {"endpoint": ENDPOINTS[name], "registered_tasks": len(plan["items"]),
                                   "phases": dict(phases), "closed_outcomes": {k: dict(v) for k, v in statuses.items()},
                                   "closed_pair_discordances": dict(paired), "verification_pending_pairs": pending_verification,
                                   "host_invocations": dict(host),
                                   "all_sealed_observed_worker_seconds": occupancy}
    output["registry_tasks"] = len(output["rows"])
    output["task_phases"] = dict(Counter(r["phase"] for r in output["rows"]))
    with args.output.open("x") as f:
        json.dump(output, f, indent=2)
        f.write("\n")
    print(json.dumps({"output": str(args.output), "registry_tasks": output["registry_tasks"],
                      "task_phases": output["task_phases"]}))


if __name__ == "__main__":
    main()
