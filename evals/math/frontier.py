"""Freeze all five publicly released Epoch AI Tier 3 and Tier 4 sample problems."""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen


SOURCE = 'https://epoch.ai/frontiermath/tiers-1-4/benchmark-problems'
LICENSE = 'https://creativecommons.org/licenses/by/4.0/'
REVISION = '356143df9ecc151519a1231705143a4847cefde9'
ARCHIVE = (f'https://raw.githubusercontent.com/AnyEvalOrg/eval-frontiermath-public/{REVISION}/'
           'frontiermath_public/data/problems.jsonl.gz')
SHA256 = '98fa81438b3494d26099e20372f11a64abfe877a6d15dde36339a15e7a67c6c5'
TEXT_SHA256 = '0760f21ef85c0eb92b1e92ad23b9a5360bd7f6317fd7392251225a3f390143e9'
SEED = 'coresearch-frontier-public-20261130-v1'
ACKNOWLEDGMENT = 'We thank David Matolcsi for pointing out a typo in the problem statement of this problem.'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_archive(path=None):
    if path == '-':
        compressed = sys.stdin.buffer.read()
    elif path:
        compressed = Path(path).read_bytes()
    else:
        with urlopen(ARCHIVE, timeout=30) as response:
            compressed = response.read()
    if digest(compressed) != SHA256:
        raise ValueError('archive fingerprint mismatch')
    raw = gzip.decompress(compressed)
    if digest(raw) != TEXT_SHA256:
        raise ValueError('statement collection fingerprint mismatch')
    return [json.loads(line) for line in raw.splitlines()]


def select(rows):
    high = [r for r in rows if r['tier'] in {3, 4}]
    if sorted(r['tier'] for r in high) != [3, 3, 3, 4, 4] or len({r['id'] for r in high}) != 5:
        raise ValueError('incomplete public high-tier collection')
    high.sort(key=lambda r: digest(f"{SEED}|{r['id']}".encode()))
    return [(f'frontier-{i:02}', r) for i, r in enumerate(high, 1)]


def write_questions(rows, output):
    statements, items = [], []
    for identifier, row in select(rows):
        original = row['statement']
        question = original.removesuffix(ACKNOWLEDGMENT).rstrip() if original.endswith(ACKNOWLEDGMENT) else original
        statements.append(json.dumps({'id': identifier, 'question': question}, ensure_ascii=False,
                                     separators=(',', ':')) + '\n')
        items.append({'id': identifier, 'source_id': row['id'], 'tier': row['tier'], 'title': row['title'],
                      'source_statement_sha256': digest(original.encode()), 'question_sha256': digest(question.encode())})
    data = ''.join(statements).encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    return {'source': SOURCE, 'license': LICENSE, 'attribution': 'Epoch AI and contributing mathematicians',
            'archive_url': ARCHIVE, 'archive_sha256': SHA256, 'seed': SEED, 'question_file_sha256': digest(data),
            'editorial_credit_removed_from_solver_text': ACKNOWLEDGMENT, 'items': items}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', help='pinned gzip file or - for stdin; defaults to pinned download')
    parser.add_argument('--output', type=Path, required=True, help='statement-only JSONL file')
    parser.add_argument('--manifest', type=Path, help='provenance, stored separately from solver input')
    args = parser.parse_args()
    manifest = write_questions(read_archive(args.archive), args.output)
    if args.manifest:
        args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(manifest['question_file_sha256'])
