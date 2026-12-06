import copy
import unittest
from scheduler import dispatch


def t(time=1,slots=1,deps=()):
    return dict(time=time,slots=slots,deps=list(deps))


class SchedulerTests(unittest.TestCase):
    def test_downstream_longest_path(self):
        rows={"a":t(8),"b":t(1),"c":t(1,deps=["b"]),"d":t(9,deps=["c"]),"e":t(2,deps=["b"])}
        for tasks in [rows,dict(reversed(rows.items()))]:
            self.assertEqual(dispatch(tasks,[],[],1),["b"])

    def test_max_not_sum_across_fanout(self):
        rows={"wide":t(1),"deep":t(1),"w1":t(4,deps=["wide"]),"w2":t(4,deps=["wide"]),"d":t(6,deps=["deep"])}
        self.assertEqual(dispatch(rows,[],[],1),["deep"])

    def test_running_and_skip(self):
        rows={"busy":t(1,2),"a":t(9,3),"b":t(8,1),"c":t(6,2),"d":t(1,1)}
        self.assertEqual(dispatch(rows,[],["busy"],4),["b","d"])

    def test_snapshot_and_ties(self):
        rows={"z":t(),"b":t(deps=["a"]),"a":t(),"c":t()}
        state=copy.deepcopy(rows)
        self.assertEqual(dispatch(rows,[],[],6),["a","c","z"])
        self.assertEqual(dispatch(rows,["a"],[],6),["b","c","z"])
        self.assertEqual(rows,state)

    def test_invalid_graph_even_if_done(self):
        for rows,done in [({"a":t(deps=["a"])},["a"]),({"a":t(deps=["b"]),"b":t(deps=["a"])},["a","b"]),
                          ({"a":t(deps=["missing"])},[])]:
            with self.assertRaises(ValueError):
                dispatch(rows,done,[],2)

    def test_invalid_state_and_oversize_pending(self):
        rows={"a":t(1,3),"b":t()}
        self.assertEqual(dispatch(rows,[],[],1),["b"])
        for done,running in [([],["a"]),(["b"],["b"]),(["x"],[]),([],["x"])]:
            with self.assertRaises(ValueError):
                dispatch(rows,done,running,2)
