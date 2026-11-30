"""Score sealed core exports against a separate key; model text is never executed."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

if __package__:
    from .prepare import integer
else:
    from prepare import integer


SCORED = {'correct', 'incorrect', 'malformed_final', 'solver_timeout'}


def last_final(text):
    payload = None
    for line in (text or '').splitlines():
        if line.startswith('FINAL:'):
            payload = line[len('FINAL:'):].strip()
    return payload


def grade(row, reference):
    if row is None:
        return 'unattempted'
    state = row.get('state')
    if state == 'complete':
        payload = last_final(row.get('final_text'))
        actual = integer(payload)
        if actual is None:
            return 'malformed_final'
        return 'correct' if actual == reference else 'incorrect'
    if state == 'failed':
        if row.get('reason') in {'solver_timeout', 'solver_deadline', 'task_time_limit'}:
            return 'solver_timeout'
        return 'execution_failed'
    if state == 'stopped':
        return 'stopped'
    if state == 'active':
        started = any(call.get('started') for call in row.get('calls', []))
        return 'in_progress' if started else 'unattempted'
    raise ValueError(f'unknown item state: {state!r}')


def wilson(correct, n):
    if not n:
        return None
    z = 1.959963984540054
    p = correct / n
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denominator
    return [max(0.0, center - half), min(1.0, center + half)]


def call_costs(row):
    calls = [c for c in (row or {}).get('calls', []) if c.get('started')]
    walls = [c['wall_seconds'] for c in calls if c.get('wall_seconds') is not None]
    reported = [c['usage'] for c in calls if isinstance(c.get('usage'), dict) and c['usage']]
    totals = {}
    # Sum a field only when every dispatched call provided it. A missing field is unknown.
    if calls and len(reported) == len(calls):
        for field in set.intersection(*(set(u) for u in reported)):
            values = [u[field] for u in reported]
            if all(type(v) is int and v >= 0 for v in values):
                totals[field] = sum(values)
    return {'calls': len(calls), 'calls_by_model': dict(Counter(c['model'] for c in calls)),
            'calls_with_wall': len(walls), 'calls_with_usage': len(reported),
            'sum_call_wall_seconds': sum(walls) if calls and len(walls) == len(calls) else None,
            'usage': totals or None}


def score_arm(records, ids, key, *, grade_submission=grade, normalize_key=integer):
    by_id = {}
    for row in records:
        identifier = row['id']
        if identifier not in ids or identifier in by_id:
            raise ValueError(f'unexpected or duplicate result: {identifier}')
        by_id[identifier] = row
    items = {}
    for identifier in ids:
        reference = normalize_key(key[identifier])
        if reference is None:
            raise ValueError(f'invalid reference for {identifier}')
        row = by_id.get(identifier)
        items[identifier] = {'outcome': grade_submission(row, reference), **call_costs(row)}
    counts = Counter(item['outcome'] for item in items.values())
    scored = sum(counts[s] for s in SCORED)
    correct = counts['correct']
    return {'planned': len(ids), 'scored': scored, 'counts': dict(counts),
            'correct_over_planned': [correct, len(ids)],
            'accuracy_on_scored': correct / scored if scored else None,
            'wilson95_on_scored': wilson(correct, scored), 'items': items}


def compare(first, second):
    counts = Counter()
    for identifier, a_item in first['items'].items():
        a = a_item['outcome']
        b = second['items'][identifier]['outcome']
        if a not in SCORED or b not in SCORED:
            counts['unpaired'] += 1
        elif a == 'correct':
            counts['both_correct' if b == 'correct' else 'first_only'] += 1
        else:
            counts['second_only' if b == 'correct' else 'neither'] += 1
    n = len(first['items']) - counts['unpaired']
    wins, losses = counts['second_only'], counts['first_only']
    discordant = wins + losses
    tail = sum(math.comb(discordant, i) for i in range(min(wins, losses) + 1))
    return {**{k: counts[k] for k in ('both_correct','first_only','second_only','neither','unpaired')},
            'paired_n': n, 'second_minus_first': (wins - losses) / n if n else None,
            'exact_mcnemar_two_sided_p': min(1.0, 2 * tail / 2 ** discordant) if n else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=Path(__file__).with_name('manifest.json'))
    parser.add_argument('--split', choices=('dev','holdout','extension'), required=True)
    parser.add_argument('--key', required=True, help='evaluator key JSON path or - for stdin')
    parser.add_argument('--arm', action='append', required=True, metavar='NAME=EXPORT.json')
    parser.add_argument('--compare', nargs=2, metavar=('FIRST','SECOND'))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    ids = [i['id'] for i in manifest['splits'][args.split]['items']]
    key = json.loads(sys.stdin.read() if args.key == '-' else Path(args.key).read_text(encoding='utf-8'))
    arms = {}
    for argument in args.arm:
        name, separator, filename = argument.partition('=')
        if not separator or not name or name in arms:
            parser.error('give each arm one unique NAME=FILE')
        arms[name] = score_arm(json.loads(Path(filename).read_text(encoding='utf-8')), ids, key)
    report = {'split': args.split, 'arms': arms}
    if args.compare:
        a, b = args.compare
        if a == b or a not in arms or b not in arms:
            parser.error('choose two distinct named arms for --compare')
        report['paired'] = {'first': a, 'second': b, **compare(arms[a], arms[b])}
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
