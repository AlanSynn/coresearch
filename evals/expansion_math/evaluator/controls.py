"""Replay evaluator fixtures, mathematically invalid witnesses, and packet fingerprints."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import grade


def response(item, obj):
    return grade.grade_response(item, "FINAL: " + json.dumps(obj))


def bad_witnesses(fixtures):
    bad = deepcopy(fixtures)
    bad["cert-01"][1] = bad["cert-01"][0]
    graph = bad["cert-02"]
    for i, j in combinations(range(4), 2):
        graph[i] |= 1 << j
        graph[j] |= 1 << i
    bad["cert-03"][1] = bad["cert-03"][0]
    bad["cert-04"][1][0] += 1
    bad["cert-05"][0][2] ^= 1
    bad["cert-06"] = [-v for v in bad["cert-06"]]
    bad["cert-07"][-1] = [2, 3]
    bad["cert-08"][2][0] += 1
    return bad


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    fixtures = json.loads((ROOT / "evaluator/positive_certificates.json").read_text())
    invalid = bad_witnesses(fixtures)
    positives, negatives = {}, {}
    for item in fixtures:
        positives[item] = response(item, fixtures[item])
        negatives[item] = response(item, invalid[item])
    assert set(positives.values()) == {"verified_certificate"}
    assert set(negatives.values()) == {"rejected_certificate"}
    graph = fixtures["cert-02"].copy()
    for i, j in combinations(range(5), 2):
        graph[i] &= ~(1 << j)
        graph[j] &= ~(1 << i)
    assert response("cert-02", graph) == "rejected_certificate"
    assert grade.positive_semidefinite([[0, 0], [0, 2]])
    assert not grade.positive_semidefinite([[0, 1], [1, 0]])
    assert not grade.positive_semidefinite([[1, 2], [2, 1]])
    # A wrong PSD condition can incorrectly accept a strictly separating functional.
    assert not grade.separator([-1 if t == (0, 0, 6) else 0 for t in grade.monomials(6)])
    assert sorted(grade.KEYS) == sorted(row["id"] for row in manifest["items"] if row["track"] == "integer")
    for item, value in grade.KEYS.items():
        assert grade.grade_response(item, f"FINAL: {value}") == "correct_integer"
        assert grade.grade_response(item, f"FINAL: {int(value) + 1}") == "wrong_integer"
        assert grade.grade_response(item, f"FINAL: {value}\nFINAL: UNKNOWN") == "abstained"
    for filename, digest in manifest["packet_sha256"].items():
        assert sha256((ROOT / filename).read_bytes()).hexdigest() == digest
    for filename, digest in manifest["evaluator_sha256"].items():
        assert sha256((ROOT / filename).read_bytes()).hexdigest() == digest
    for row in manifest["items"]:
        assert sha256((ROOT / row["path"]).read_bytes()).hexdigest() == row["sha256"]
    print(json.dumps({"positive_certificates": positives, "damaged_certificates": negatives,
                      "integer_reference_and_wrong_value_pairs": len(grade.KEYS),
                      "frozen_task_files_verified": len(manifest["items"]),
                      "instances": dict(Counter(row["track"] for row in manifest["items"]))}, indent=2))


if __name__ == "__main__":
    main()
