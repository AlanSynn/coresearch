import json
import tempfile
import unittest
from pathlib import Path

from evals.math import exact_expression, frontier, frontier_score


def complete(answer):
    return {'state': 'complete', 'final_text': 'Working.\nFINAL: ' + answer}


class FrontierTests(unittest.TestCase):
    def test_exact_equivalence_across_formula_notations(self):
        ref = r'\(\frac{\sqrt{2}}{4}+\frac{\sqrt{2}}{2}e^{-200\sqrt{2}-\frac{1}{5}}\)'
        values = [r'\boxed{\sqrt{8}/8*(1+2\exp(-200\sqrt{2}-0.2))}',
                  '1/(2*sqrt(2))+1/(sqrt(2)*exp(200*sqrt(2)+1/5))',
                  'sqrt(2)*(exp(200*sqrt(2)+1/5)+2)/(4*exp(200*sqrt(2)+1/5))']
        for value in values:
            self.assertTrue(exact_expression.equivalent(ref,value), value)
        self.assertFalse(exact_expression.equivalent(ref,'sqrt(2)/4'))
        self.assertFalse(exact_expression.equivalent(ref,'sqrt(2)/4+exp(-280)'))

    def test_symbolic_review_is_distinct_from_wrong_or_timed_out(self):
        ref = r'\frac{\sqrt{5}}{3}'
        self.assertEqual(frontier_score.grade(complete('sin(pi)'),ref), 'symbolic_review')
        self.assertEqual(frontier_score.grade(complete("open('/tmp/file')"),ref), 'symbolic_review')
        self.assertEqual(frontier_score.grade(complete('(((20^64)^64)^64)^64'),ref), 'symbolic_review')
        self.assertEqual(frontier_score.grade(complete('sqrt(5)/4'),ref), 'incorrect')
        self.assertEqual(frontier_score.grade(complete('4'),'4.'), 'correct')
        self.assertEqual(frontier_score.grade({'state':'failed','reason':'solver_deadline'},ref), 'solver_timeout')

    def test_all_five_once_with_blind_inputs_and_tier_denominators(self):
        rows = [{'id': str(n), 'tier': tier, 'title': f'Public title {n}', 'statement': 'Question?',
                 'answer': '2.'} for n,tier in enumerate([4,3,1,3,2,4,3])]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'blind.jsonl'
            manifest = frontier.write_questions(rows,p)
            self.assertEqual(len(manifest['items']),5)
            self.assertEqual({tuple(json.loads(l)) for l in p.read_text().splitlines()}, {('id','question')})
        items = [dict(complete('2'),id=i) for i,row in frontier.select(rows)]
        report = frontier_score.generate_report(rows,{'a':items,'b':items[:4]},('a','b'))['groups']
        self.assertEqual(report['tier_4']['arms']['a']['correct_over_planned'],[2,2])
        self.assertEqual(report['tier_3']['arms']['a']['correct_over_planned'],[3,3])
        self.assertEqual(report['all']['paired']['unpaired'],1)
