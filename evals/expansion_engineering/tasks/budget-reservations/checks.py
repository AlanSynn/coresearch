import copy
import unittest
from ledger import reconcile


def e(i, op, amount=None, p="p", j="j"):
    event = dict(eid=str(i), project=p, job=j, op=op)
    if amount is not None:
        event["amount"] = amount
    return event


class LedgerTests(unittest.TestCase):
    def test_duplicate_deliveries_both_outcomes(self):
        a, b, c = e(1, "reserve", 8), e(2, "reserve", 4, j="k"), e(3, "cancel")
        rows = [a, a.copy(), b, c, b.copy()]
        expected = ({'p': dict(spent=0, held=0, available=10)}, ["2"])
        self.assertEqual(reconcile({"p": 10}, iter(rows)), expected)

    def test_conflicting_eid(self):
        with self.assertRaises(ValueError):
            reconcile({"p": 7}, [e(1, "reserve", 9), e(1, "reserve", 1)])

    def test_overrun_and_isolation(self):
        events = [e(1, "reserve", 3), e(2, "reserve", 4, p="q"), e(3, "settle", 11),
                  e(4, "reserve", 0, j="next")]
        a = copy.deepcopy(events)
        reports, rejected = reconcile({"p": 8, "q": 9, "r": 0}, events)
        self.assertEqual(reports, {"p": dict(spent=11, held=0, available=-3),
                                   "q": dict(spent=0, held=4, available=5),
                                   "r": dict(spent=0, held=0, available=0)})
        self.assertEqual(rejected, ["4"])
        self.assertEqual(events, a)

    def test_lifecycle_and_zero_hold(self):
        ops = [e(1,"settle",0), e(2,"reserve",0), e(3,"reserve",1), e(4,"settle",2),
               e(5,"cancel"), e(6,"reserve",1)]
        self.assertEqual(reconcile({"p": 3}, ops), ({"p":dict(spent=2,held=0,available=1)}, ["1","3","5","6"]))

    def test_denied_can_retry_new_delivery(self):
        events = [e(1,"reserve",11), e(2,"reserve",8), e(3,"cancel"), e(4,"reserve",8,j="k")]
        self.assertEqual(reconcile({"p":10}, events), ({"p":dict(spent=0,held=8,available=2)},["1"]))

    def test_invalid_inputs(self):
        for limits, events in [({"p":-1}, []), ({"p":True}, []), ({"p":4}, [e(1,"reserve",True)]),
                               ({"p":4}, [e(1,"settle",-1)]), ({"p":1},[e(1,"other")]), ({},[e(1,"cancel")])]:
            with self.subTest(limits=limits,events=events), self.assertRaises(ValueError):
                reconcile(limits,events)
