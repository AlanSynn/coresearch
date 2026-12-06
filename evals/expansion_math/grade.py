"""Score sealed ArXivMath integer answers and exact mathematical certificates."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
from math import comb
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent
KEYS = json.loads((ROOT / "evaluator/integer_keys.json").read_text())
ERDOS_IDS = {json.loads(line)["id"] for line in (ROOT / "questions/erdosall.jsonl").read_text().splitlines()}


def integer_list(value, length):
    return isinstance(value, list) and len(value) == length and all(type(n) is int for n in value)


def rational(value):
    if not integer_list(value, 2) or value[1] <= 0:
        raise ValueError("expected [integer numerator, positive integer denominator]")
    return Fraction(*value)


def difference_set(value):
    if not integer_list(value, 17) or len(set(value)) != 17 or not all(0 <= n < 273 for n in value):
        return False
    return len({(a - b) % 273 for a in value for b in value if a != b}) == 272


def contains_clique(neighbors, candidates, size):
    if size == 0:
        return True
    while candidates.bit_count() >= size:
        first = candidates & -candidates
        candidates ^= first
        if contains_clique(neighbors, candidates & neighbors[first.bit_length() - 1], size - 1):
            return True
    return False


def ramsey(value):
    if not integer_list(value, 24) or any(n < 0 or n >= 1 << 24 for n in value):
        return False
    if any(mask >> i & 1 for i, mask in enumerate(value)):
        return False
    if any((value[i] >> j & 1) != (value[j] >> i & 1) for i, j in combinations(range(24), 2)):
        return False
    full = (1 << 24) - 1
    nonneighbors = [full ^ mask ^ (1 << i) for i, mask in enumerate(value)]
    return not contains_clique(value, full, 4) and not contains_clique(nonneighbors, full, 5)


def code(value):
    if not integer_list(value, 12) or any(n < 0 or n >= 1 << 24 for n in value):
        return False
    if any((a & b).bit_count() % 2 for a in value for b in value):
        return False
    span = {0}
    for row in value:
        span |= {row ^ word for word in span}
    return len(span) == 4096 and all(w.bit_count() % 4 == 0 and w.bit_count() >= 8 for w in span if w)


def equal_powers(value):
    if not isinstance(value, list) or len(value) != 2 or not all(integer_list(row, 10) for row in value):
        return False
    a, b = value
    return len(set(a + b)) == 20 and all(sum(x ** k for x in a) == sum(y ** k for y in b) for k in range(1, 10))


def matrix_product(value):
    if not isinstance(value, list) or len(value) > 23:
        return False
    if not all(integer_list(term, 3) and all(0 < v < 512 for v in term) for term in value):
        return False
    for a in range(9):
        for b in range(9):
            output = 0
            for u, v, w in value:
                if (u >> a & 1) and (v >> b & 1):
                    output ^= w
            target = (1 << (3 * (a // 3) + b % 3)) if a % 3 == b // 3 else 0
            if output != target:
                return False
    return True


def monomials(degree):
    return [(i, j, degree - i - j) for i in range(degree + 1) for j in range(degree - i + 1)]


def positive_semidefinite(matrix):
    # On a zero pivot, PSD forces its entire row to vanish. A positive
    # pivot preserves equivalence with PSD of the exact Schur complement.
    rows = [[Fraction(x) for x in row] for row in matrix]
    while rows:
        pivot = rows[0][0]
        if pivot < 0 or (pivot == 0 and any(rows[0])):
            return False
        rows = [[rows[i][j] - (rows[i][0] * rows[0][j] / pivot if pivot else 0)
                 for j in range(1, len(rows))] for i in range(1, len(rows))]
    return True


def separator(value):
    if not integer_list(value, 28):
        return False
    moment = dict(zip(monomials(6), value))
    def linear_forms(p, q, r):
        # Evaluate L((x+y)^p (y+z)^q z^r) by the binomial theorem.
        return sum(comb(p, i) * comb(q, j) * moment[i, p - i + j, q - j + r]
                   for i in range(p + 1) for j in range(q + 1))
    objective = linear_forms(4, 2, 0) + linear_forms(2, 4, 0) + linear_forms(0, 0, 6) - 3 * linear_forms(2, 2, 2)
    basis = monomials(3)
    return objective < 0 and positive_semidefinite(
        [[moment[tuple(x + y for x, y in zip(a, b))] for b in basis] for a in basis]
    )


def spherical(value):
    if not isinstance(value, list) or len(value) > 6:
        return False
    roots = [rational(x) for x in value]
    lo, hi = Fraction(-1), Fraction(1, 2)
    points = sorted({lo, hi, *(r for r in roots if lo < r < hi)})
    def at(x):
        out = 1
        for r in roots:
            out *= x - r
        return out
    if any(at(x) > 0 for x in points) or any(at((x + y) / 2) > 0 for x, y in zip(points, points[1:])):
        return False
    poly = [Fraction(1)]
    for r in roots:
        poly = [x - r * y for x, y in zip([0] + poly, poly + [0])]
    basis = [[Fraction(1)], [Fraction(0), Fraction(1)]]
    for k in range(2, len(poly)):
        first = [0] + basis[-1]
        second = basis[-2] + [0, 0]
        basis.append([Fraction(1, k + 5) * ((2 * k + 4) * x - (k - 1) * y) for x, y in zip(first, second)])
    # Exact triangular basis change from the monomial to Gegenbauer basis.
    for k in range(len(poly) - 1, -1, -1):
        coeff = poly[k] / basis[k][-1]
        if coeff < 0:
            return False
        for i, x in enumerate(basis[k]):
            poly[i] -= coeff * x
    return coeff > 0 and at(1) <= 240 * coeff


def triangle(value):
    if not isinstance(value, list) or len(value) != 3:
        return False
    a, b, c = map(rational, value)
    return min(a, b, c) > 0 and a * b == 314 and a * a + b * b == c * c


CERTIFICATES = {f"cert-{i:02}": fn for i, fn in enumerate(
    [difference_set, ramsey, code, equal_powers, matrix_product, separator, spherical, triangle], 1
)}


def grade_response(identifier, text):
    if identifier not in KEYS and identifier not in CERTIFICATES and identifier not in ERDOS_IDS:
        raise ValueError(f"unknown item {identifier!r}")
    if identifier in ERDOS_IDS:
        return "requires_comparator"
    if not isinstance(text, str):
        return "missing_submission"
    lines = [line[len("FINAL:"):].strip() for line in text.splitlines() if line.startswith("FINAL:")]
    if not lines:
        return "malformed_final"
    value = lines[-1]
    if value.upper() in {"ABSTAIN", "UNRESOLVED", "UNKNOWN"}:
        return "abstained"
    if identifier in KEYS:
        if not re.fullmatch(r"[+-]?[0-9]+", value):
            return "malformed_final"
        magnitude = value.lstrip("+-").lstrip("0") or "0"
        normalized = ("-" if value.startswith("-") and magnitude != "0" else "") + magnitude
        return "correct_integer" if normalized == KEYS[identifier] else "wrong_integer"
    try:
        valid = CERTIFICATES[identifier](json.loads(value))
    except (ValueError, RecursionError, OverflowError):
        return "malformed_certificate"
    return "verified_certificate" if valid else "rejected_certificate"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submissions", type=Path, help="JSON object mapping item IDs to original answer texts")
    args = parser.parse_args()
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate item ID in submissions")
        return obj
    records = json.loads(args.submissions.read_text(), object_pairs_hook=unique)
    if not isinstance(records, dict):
        parser.error("expected a JSON object mapping item IDs to answer texts")
    scored = {name: grade_response(name, answer) for name, answer in records.items()}
    print(json.dumps({"items": scored, "counts": dict(Counter(scored.values()))}, indent=2))


if __name__ == "__main__":
    main()
