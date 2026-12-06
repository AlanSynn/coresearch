import copy
import random
import unittest
from report import summarize


def r(t,a,n,state="completed",s=None):
    row=dict(task=t,arm=a,attempt=n,state=state)
    if s is not None:
        row["score"]=s
    return row


class PairTests(unittest.TestCase):
    def test_earliest_admissible_not_best(self):
        rows=[r("x","a",5,s=20),r("x","a",1,"invalid"),r("x","b",4,s=5),r("x","a",3,s=4)]
        self.assertEqual(summarize(["x"],("a","b"),rows)["pairs"],[("x",1)])

    def test_timeout_censors(self):
        rows=[r("x","b",3,s=7),r("x","b",1,"timeout"),r("x","a",2,s=8),r("y","a",1,"invalid")]
        out=summarize(["y","x"],("a","b"),rows)
        self.assertEqual(out["excluded"],[("y","missing","missing"),("x","completed","timeout")])
        self.assertIsNone(out["mean_delta"])

    def test_order_duplicates_and_scores(self):
        rows=[r(t,a,1,s=s) for t,values in [("z",(1,3)),("b",(0,0)),("c",(5,0))]
              for a,s in zip(("a","b"),values)]
        rows.append(dict(rows[0]))
        random.Random(49).shuffle(rows)
        before=copy.deepcopy(rows)
        out=summarize(["c","z","b"],("a","b"),iter(rows))
        self.assertEqual(out,dict(pairs=[("c",-5),("z",2),("b",0)],excluded=[],wins=1,losses=1,ties=1,mean_delta=-1))
        self.assertEqual(rows,before)

    def test_conflicts_even_if_void(self):
        for rows in [[r("x","a",1,s=2),r("x","a",1,s=3)],
                     [r("x","a",1,"invalid"),r("x","a",1,"timeout")]]:
            with self.assertRaises(ValueError):
                summarize(["x"],("a","b"),rows)

    def test_bad_row_identity_and_scores(self):
        for row in [r("y","a",1,s=0),r("x","z",1,s=0),r("x","a",True,s=0),r("x","a",0,s=0),
                    r("x","a",2,"open"),r("x","a",1),r("x","a",1,s=True),r("x","a",1,s=float("inf"))]:
            with self.subTest(row=row),self.assertRaises(ValueError):
                summarize(["x"],("a","b"),[row])

    def test_ignored_score_missing_and_reversed_arms(self):
        rows=[r("x","b",1,s=8),r("x","a",1,s=2),r("q","a",1,"timeout",s="unknown")]
        out=summarize(["q","x"],("b","a"),rows)
        self.assertEqual(out["pairs"],[("x",-6)])
        self.assertEqual(out["excluded"],[("q","missing","timeout")])
