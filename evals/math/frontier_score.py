"""Grade sealed high-tier exports using the published key in memory."""

import argparse
import json
from pathlib import Path

if __package__:
    from . import exact_expression, frontier, prepare, score
else:
    import exact_expression
    import frontier
    import prepare
    import score


def grade(row, reference):
    numeral = prepare.integer(reference.rstrip('.').strip())
    if numeral is not None or row is None or row.get('state') != 'complete':
        return score.grade(row, numeral)
    candidate = score.last_final(row.get('final_text'))
    if not candidate:
        return 'malformed_final'
    try:
        equal = exact_expression.equivalent(reference, candidate)
    except exact_expression.Unsupported:
        return 'symbolic_review'
    return 'correct' if equal else 'incorrect'


def generate_report(rows, arms, comparison=None):
    cohort = frontier.select(rows)
    key = {i: r['answer'] for i, r in cohort}
    groups = {'all': list(key), **{f'tier_{t}': [i for i,r in cohort if r['tier'] == t] for t in (3,4)}}
    results = {}
    for group, ids in groups.items():
        summaries = {}
        for name, records in arms.items():
            selected = records if group == 'all' else [r for r in records if r['id'] in ids]
            summaries[name] = score.score_arm(selected, ids, key, grade_submission=grade,
                                               normalize_key=lambda published: published)
        output = {'arms': summaries}
        if comparison:
            first, second = comparison
            output['paired'] = {'first': first, 'second': second,
                                **score.compare(summaries[first], summaries[second])}
        results[group] = output
    return {'source': frontier.SOURCE, 'archive_sha256': frontier.SHA256,
            'metric': 'exact final mathematical answer; proof quality is a separate assessment',
            'groups': results}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', help='pinned gzip or - for stdin; defaults to pinned download')
    parser.add_argument('--arm', action='append', required=True, metavar='NAME=EXPORT.json')
    parser.add_argument('--compare', nargs=2, metavar=('FIRST','SECOND'))
    args = parser.parse_args()
    arms = {}
    for argument in args.arm:
        name, delimiter, filename = argument.partition('=')
        if not delimiter or not name or name in arms:
            parser.error('give each arm one unique NAME=FILE')
        arms[name] = json.loads(Path(filename).read_text(encoding='utf-8'))
    if args.compare and (len(set(args.compare)) != 2 or any(name not in arms for name in args.compare)):
        parser.error('choose two distinct named arms for --compare')
    print(json.dumps(generate_report(frontier.read_archive(args.archive), arms, args.compare),
                     ensure_ascii=False, allow_nan=False, indent=2))
