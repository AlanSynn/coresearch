"""Prepare statement-only solver inputs for the frozen ArXivMath integer pilot."""

import argparse
import hashlib
import json
import re
from collections import deque
from pathlib import Path
from urllib.request import urlopen


SEED = "coresearch-arxivmath-integer-20261130-v1"
MIRROR = "wenhaochai/llm-sampling"
REVISION = "c6e2d3ca8d11b80f29fccc75eb6f098b2dbb876f"
# Git blob objects pin the exact JSONL transport, independently of the branch.
SOURCES = {
    "0626": (48, "942da67f807fb91fc11a242176b0648696e2ba19"),
    "0826": (57, "17d2cbd88f935fc15a4856138d464158fb43852d"),
    "0926": (53, "d53cb3cb8b8c303abe431b357d77b5ec9039fa6d"),
    "1026": (47, "e07e35538b78b486b476c360c9f26ab9c9917ae3"),
}


def integer(text):
    """Recognize a literal decimal integer with optional common TeX wrappers."""
    if not isinstance(text, str):
        return None
    value = text.strip().replace('−', '-')
    wrappers = ((r'\(', r'\)'), (r'\[', r'\]'), ('$$', '$$'), ('$', '$'),
                (r'\boxed{', '}'))
    while value:
        for left, right in wrappers:
            if value.startswith(left) and value.endswith(right):
                value = value[len(left):-len(right)].strip()
                break
        else:
            if value.startswith(r'\displaystyle'):
                value = value[len(r'\displaystyle'):].strip()
                continue
            break
    if not re.fullmatch(r'[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)', value):
        return None
    magnitude = value.replace(',', '').lstrip('+-').lstrip('0') or '0'
    return ('-' if value.startswith('-') and magnitude != '0' else '') + magnitude


def read_source(month, directory=None):
    filename = f'ma_arxivmath-{month}.jsonl'
    if directory is not None:
        raw = (directory / filename).read_bytes()
    else:
        url = f'https://raw.githubusercontent.com/{MIRROR}/{REVISION}/data/raw/{filename}'
        with urlopen(url, timeout=30) as response:
            raw = response.read()
    count, expected = SOURCES[month]
    actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    if actual != expected:
        raise ValueError(f'{month}: source fingerprint mismatch')
    records = [json.loads(line) for line in raw.decode('utf-8').splitlines()]
    if len(records) != count or len({r['problem_idx'] for r in records}) != count:
        raise ValueError(f'{month}: missing or duplicate problem indices')
    return records


def select(records):
    pools = {}
    for month, rows in records.items():
        eligible = [r for r in rows if integer(r['answer']) is not None]
        def order(row):
            key = f"{SEED}|{month}|{row['problem_idx']}"
            return hashlib.sha256(key.encode()).digest()
        pools[month] = deque(sorted(eligible, key=order))
    counts = {month: len(pool) for month, pool in pools.items()}
    seen_papers = set()

    def choose(months, n, prefix):
        selected = []
        while len(selected) < n:
            if not any(pools[month] for month in months):
                raise ValueError('insufficient distinct eligible source papers')
            for month in months:
                if not pools[month]:
                    continue
                row = pools[month].popleft()
                paper = str(row['source']).strip()
                if not re.fullmatch(r'[0-9]{4}\.[0-9]{4,5}(?:v[0-9]+)?', paper):
                    raise ValueError(f'{month}: invalid source-paper identifier')
                paper = paper.split('v')[0]
                if paper in seen_papers:
                    continue
                seen_papers.add(paper)
                identifier = f'{prefix}-{len(selected) + 1:02d}'
                selected.append((identifier, month, paper, row))
                if len(selected) == n:
                    break
        return selected

    development = choose(['0626'], 8, 'dev')
    evaluation = choose(['1026', '0926', '0826'], 24, 'test')
    return {'dev': development, 'holdout': evaluation[:16], 'extension': evaluation[16:]}, counts


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def prepare(directory, output, key=None):
    if key is not None and key.resolve().is_relative_to(output.resolve()):
        raise ValueError('put the evaluator key outside the solver input directory')
    records = {month: read_source(month, directory) for month in SOURCES}
    splits, counts = select(records)
    output.mkdir(parents=True, exist_ok=True)
    manifest = {'seed': SEED, 'snapshot': REVISION, 'eligible': counts, 'splits': {}}
    answers = {}
    for split, selected in splits.items():
        lines, provenance = [], []
        for identifier, month, paper, row in selected:
            question = row['problem']
            lines.append(json_text({'id': identifier, 'question': question}) + '\n')
            provenance.append({'id': identifier, 'dataset': f'MathArena/arxivmath-{month}',
                               'problem_idx': row['problem_idx'], 'source': paper,
                               'question_sha256': hashlib.sha256(question.encode()).hexdigest()})
            answers[identifier] = integer(row['answer'])
        data = ''.join(lines).encode('utf-8')
        (output / f'{split}.jsonl').write_bytes(data)
        manifest['splits'][split] = {'sha256': hashlib.sha256(data).hexdigest(),
                                     'items': provenance}
    if key:
        key.parent.mkdir(parents=True, exist_ok=True)
        key.write_text(json_text(answers) + '\n', encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, help='local directory of the pinned raw JSONL files')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--key', type=Path, help='optional evaluator-only output, outside solver input')
    parser.add_argument('--manifest', type=Path, help='write provenance separately from solver inputs')
    args = parser.parse_args()
    result = prepare(args.sources, args.output, args.key)
    if args.manifest:
        args.manifest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({s: {'n': len(v['items']), 'sha256': v['sha256']}
                      for s, v in result['splits'].items()}, indent=2))
