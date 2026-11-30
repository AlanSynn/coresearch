import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evals.math import prepare, score


class MathPilotTests(unittest.TestCase):
    def test_literal_integer(self):
        self.assertEqual(prepare.integer(r'\[ \boxed{-02,000} \]'), '-2000')
        self.assertEqual(prepare.integer('−000'), '0')
        self.assertEqual(prepare.integer('9' * 5000), '9' * 5000)
        for text in ('1,2', '{3}', '3 or 5', '2**3', '3.5', r'\frac{6}{2}', None):
            self.assertIsNone(prepare.integer(text))

    def test_verified_sources_and_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sources = {}
            for month in prepare.SOURCES:
                rows = [{'problem_idx': i, 'source': f'26{month[:2]}.{i:05}',
                         'problem': f'Question {month} {i}', 'answer': str(99 + i)}
                        for i in range(1, 13)]
                raw = ''.join(json.dumps(r) + '\n' for r in rows).encode()
                blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
                sources[month] = len(rows), blob
                (root / f'ma_arxivmath-{month}.jsonl').write_bytes(raw)
            with patch.dict(prepare.SOURCES, sources, clear=True):
                manifest = prepare.prepare(root, root / 'blind', root / 'evaluator' / 'key.json')
                generated = root / 'blind' / 'holdout.jsonl'
                self.assertEqual(hashlib.sha256(generated.read_bytes()).hexdigest(),
                                 manifest['splits']['holdout']['sha256'])
                self.assertEqual({tuple(json.loads(l)) for l in generated.read_text().splitlines()},
                                 {('id', 'question')})
                papers = [item['source'] for split in manifest['splits'].values() for item in split['items']]
                self.assertEqual(len(papers), len(set(papers)))
                self.assertEqual(len(papers), 32)
                self.assertEqual(len(json.loads((root / 'evaluator' / 'key.json').read_text())), 32)
                with self.assertRaisesRegex(ValueError, 'outside'):
                    prepare.prepare(root, root / 'blind', root / 'blind' / 'key.json')
                (root / 'ma_arxivmath-0626.jsonl').write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'fingerprint'):
                    prepare.read_source('0626', root)

    def test_last_physical_final_and_incomplete_results(self):
        row = {'state': 'complete', 'final_text': 'FINAL: 3\nCHECK: satisfied\nFINAL: 4', 'answer': '3'}
        self.assertEqual(score.grade(row, '4'), 'correct')
        for suffix in ('\nFINAL:', '\nFINAL:\n4', '\nFINAL: 2+2'):
            self.assertEqual(score.grade(dict(row, final_text=row['final_text'] + suffix), '4'), 'malformed_final')
        self.assertEqual(score.grade(None, '1'), 'unattempted')
        self.assertEqual(score.grade({'state': 'failed', 'reason': 'solver_deadline'}, '1'), 'solver_timeout')
        self.assertEqual(score.grade({'state': 'failed', 'reason': 'transport_timeout'}, '1'), 'execution_failed')

    def test_matched_discordances_and_unknown_resource_usage(self):
        ids = ['a', 'b', 'c', 'd']
        key = dict.fromkeys(ids, '1')
        def arm(values):
            return score.score_arm([{'id': i, 'state': 'complete', 'final_text': 'FINAL: ' + v}
                                    for i, v in zip(ids, values)], ids, key)
        a, b = arm(['1', '0', '1']), arm(['1', '1', '0', '1'])
        paired = score.compare(a, b)
        self.assertEqual([paired[k] for k in ('both_correct','first_only','second_only','neither','unpaired')],
                         [1, 1, 1, 0, 1])
        self.assertEqual(paired['exact_mcnemar_two_sided_p'], 1)
        self.assertEqual(a['correct_over_planned'], [2, 4])
        self.assertEqual(a['scored'], 3)
        costs = score.call_costs({'calls': [{'model': 'owner', 'started': 't', 'usage': {'output': 2}},
                                            {'model': 'driver', 'started': 't', 'usage': None}]})
        self.assertEqual(costs['calls'], 2)
        self.assertIsNone(costs['usage'])
        self.assertIsNone(costs['sum_call_wall_seconds'])
        lower, upper = score.wilson(3, 8)
        self.assertAlmostEqual(lower, 0.1368, places=3)
        self.assertAlmostEqual(upper, 0.6943, places=3)
