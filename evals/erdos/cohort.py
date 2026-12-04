"""Prepare Epoch's complete paper-era FrontierMath Erdős cohort from pinned sources."""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from urllib.request import urlopen


REPOSITORY = 'https://github.com/epoch-research/LeanOpenProblems'
REVISION = '77882c437ca1dfefab3b27fa00f1d29788100311'
RAW = f'https://raw.githubusercontent.com/epoch-research/LeanOpenProblems/{REVISION}'
MANIFEST = Path(__file__).with_name('manifest.json')
DATASETS = {
    'erdos': ('488aade228ec37880b8fec178c173c07d279bb53', 50),
    'erdos_autoformalized': ('9cbe1d3c12998c786b7c2cd99ce28a21b6631f66', 18),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source(path, upstream):
    if upstream is not None:
        return subprocess.check_output(['git', '-C', str(upstream), 'show', f'{REVISION}:{path}'])
    with urlopen(f'{RAW}/{path}', timeout=45) as response:
        return response.read()


def sketch(raw):
    """Match apn.dataset.strip_license_header on these frozen statement files."""
    text = raw.decode('utf-8')
    stripped = text.lstrip()
    if stripped.startswith('/-') and not stripped.startswith('/--'):
        header, end, body = stripped.partition('-/')
        if end and 'copyright' in header.lower():
            return body.lstrip().encode('utf-8')
    return raw


def validate(items):
    if Counter(row['dataset'] for row in items) != {k: n for k, (_, n) in DATASETS.items()}:
        raise ValueError('unexpected counts in the two Bloom subsets')
    if len({row['id'] for row in items}) != 68:
        raise ValueError('expected 68 distinct declarations')
    counts = Counter(row['number'] for row in items)
    if len(counts) != 65 or {k: n for k, n in counts.items() if n > 1} != {508: 3, 713: 2}:
        raise ValueError('unexpected Erdős problem numbers or variant multiplicities')


def derive_manifest(upstream):
    items = []
    for dataset, (pin, _) in DATASETS.items():
        root = f'apn/data/{dataset}'
        if source(f'{root}/fc_commit', upstream).decode().strip() != pin:
            raise ValueError(f'Formal Conjectures pin mismatch for {dataset}')
        ids = json.loads(source(f'{root}/subsets/bloom_selection.json', upstream))['ids']
        rows = [json.loads(line) for line in source(f'{root}/samples.jsonl', upstream).splitlines()]
        eligible = {row['id']: row for row in rows if not row.get('excluded')}
        for identifier in ids:
            row = eligible[identifier]
            path = f"{root}/" + row.get('statement', f'Isolated/{identifier}.lean')
            raw = source(path, upstream)
            items.append({'id': identifier, 'number': row['erdos_number'], 'dataset': dataset,
                          'declaration': row.get('decl_name', identifier), 'source_path': path,
                          'source_sha256': digest(raw), 'sketch_sha256': digest(sketch(raw))})
    validate(items)
    return {'repository': REPOSITORY, 'revision': REVISION, 'config': 'configs/bloom68.yaml',
            'formal_conjectures': {k: pin for k, (pin, _) in DATASETS.items()},
            'items': sorted(items, key=lambda row: (row['number'], row['id']))}


def items():
    manifest = json.loads(MANIFEST.read_bytes())
    if (manifest['repository'] != REPOSITORY or manifest['revision'] != REVISION or
            manifest['formal_conjectures'] != {k: pin for k, (pin, _) in DATASETS.items()}):
        raise ValueError('manifest source pin mismatch')
    validate(manifest['items'])
    return {row['id']: row for row in manifest['items']}


def trusted_sketch(row, upstream):
    raw = source(row['source_path'], upstream)
    if digest(raw) != row['source_sha256']:
        raise ValueError(f"upstream statement fingerprint mismatch for {row['id']}")
    data = sketch(raw)
    if digest(data) != row['sketch_sha256']:
        raise ValueError(f"solver input fingerprint mismatch for {row['id']}")
    return data


def prepare(destination, selected, upstream):
    """Atomically publish only fresh Submission/Spec.lean files, one per selected item."""
    if destination.exists():
        raise FileExistsError(f'choose a new destination: {destination}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        cohort_dir = Path(staging) / 'cohort'
        for row in selected:
            case_dir = cohort_dir / row['id'] / 'Submission'
            case_dir.mkdir(parents=True)
            (case_dir / 'Spec.lean').write_bytes(trusted_sketch(row, upstream))
        os.rename(cohort_dir, destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    audit = commands.add_parser('audit', help='rederive and compare all 68 items with the freeze')
    audit.add_argument('--upstream', type=Path, help='local evaluator-owned upstream Git repository')
    prep = commands.add_parser('prepare', help='stage checked statements for solvers')
    prep.add_argument('--upstream', type=Path, help='read the pinned Git objects offline')
    prep.add_argument('--output', type=Path, required=True, help='new output directory')
    prep.add_argument('--item', choices=items(), help='only prepare this item, defaults to all 68')
    args = parser.parse_args()
    if args.command == 'audit':
        if derive_manifest(args.upstream) != json.loads(MANIFEST.read_bytes()):
            parser.exit(1, 'pinned upstream and local manifest differ\n')
        print('68 statement files and input hashes match across 65 Erdős problem numbers.')
    else:
        cohort = items()
        selected = [cohort[args.item]] if args.item else list(cohort.values())
        prepare(args.output, selected, args.upstream)
        print(f'Staged {len(selected)} checked statement(s) in {args.output}')


if __name__ == '__main__':
    main()
