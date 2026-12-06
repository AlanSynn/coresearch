"""Read campaign state without counting planned or pending comparisons as results."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

COHORTS = {"math49": "Integer agreement", "cert8": "Exact certificates",
           "engineering12": "Research-harness implementation", "erdos68": "Erdos complete targets",
           "codejam48": "Official Code Jam acceptance"}


def read(path):
    return json.loads(path.read_text())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    output = {"as_of": datetime.now(timezone.utc).isoformat(), "cohorts": {}, "active": [], "queued": [],
              "provider_tokens": None, "transport": "session-hosted, not authenticated native Codex"}
    for name, label in COHORTS.items():
        run = a.root / name
        plan = read(run / "plan.json")
        counts = Counter()
        closed = []
        for block in plan["blocks"]:
            initial = []
            stages_done = True
            for role in ["direct", "owner", "driver", "revisit"]:
                record = run / "records" / (block["id"] + "-" + role)
                sealed = (record / "seal.json").exists()
                empty = (record / "empty.json").exists()
                if role in ["direct", "owner"]:
                    initial.append(sealed)
                    if sealed:
                        counts["sealed_initial_task_assignments"] += len(block["items"])
                stages_done = stages_done and (sealed or empty)
                if (record / "start.json").exists():
                    counts["host_invocations_started"] += 1
                    if sealed:
                        counts["host_invocations_sealed"] += 1
                        counts["in_budget_responses"] += sum(v["reason"] is None for v in read(record / "seal.json")["items"].values())
                    else:
                        marker = read(record / "start.json")
                        packet = read(record / "packet.json")
                        output["active"].append({"run": name, "batch": record.name, "source": marker["source_ref"],
                                                 "deadline": marker["deadline_at"],
                                                 "response_files": len(list(Path(packet["response_dir"]).glob("*.txt")))})
                elif (record / "packet.json").exists():
                    output["queued"].append({"run": name, "batch": record.name})
            if all(initial):
                counts["initial_pairs_sealed"] += len(block["items"])
            if stages_done:
                counts["closed_task_pairs"] += len(block["items"])
                closed.append(block["id"])
        output["cohorts"][name] = {"label": label, "planned_tasks": len(plan["items"]), **counts, "closed_blocks": closed}
    if a.output:
        with a.output.open("x") as f:
            json.dump(output, f, indent=2)
            f.write("\n")
    print(json.dumps(output))


if __name__ == "__main__":
    main()
