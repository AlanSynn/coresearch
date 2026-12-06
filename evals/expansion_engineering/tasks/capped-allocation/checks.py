import copy
import unittest
from allocation import allocate


class AllocationTests(unittest.TestCase):
    def test_remainder_and_stable_ties(self):
        data={"z":(1,9),"c":(1,9),"b":(1,9),"a":(1,9)}
        self.assertEqual(allocate(3,data),{"a":1,"b":1,"c":1,"z":0})
        self.assertEqual(allocate(3,dict(reversed(data.items()))),allocate(3,data))

    def test_saturate_and_redistribute(self):
        data={"hot":(10,2),"mid":(4,3),"low":(2,40),"lower":(1,40)}
        self.assertEqual(allocate(16,data),{"hot":2,"mid":3,"low":7,"lower":4})

    def test_successive_binding(self):
        data={"a":(6,2),"b":(3,5),"c":(1,99)}
        self.assertEqual(allocate(10,data),{"a":2,"b":5,"c":3})

    def test_unused_and_zero(self):
        for total,data,expected in [(100,{"a":(1,2),"z":(0,50)},{"a":2,"z":0}),
                                    (10,{"z":(0,5),"a":(9,0)},{"z":0,"a":0}),
                                    (5,{},{}),(0,{"a":(1,9)},{"a":0})]:
            self.assertEqual(allocate(total,data),expected)

    def test_exact_large_remainders_and_totals(self):
        k=10**18
        self.assertEqual(allocate(1,{"a":(k,k),"z":(k+1,k)}),{"a":0,"z":1})
        self.assertEqual(allocate(k-1,{"z":(1,k),"a":(1,k)}),{"a":k//2,"z":k//2-1})
        self.assertEqual(allocate(k,{"a":(2,k),"b":(1,k)}),{"a":666666666666666667,"b":333333333333333333})

    def test_reject_invalid_without_mutation(self):
        data={"a":(4,1),"b":(2,9)}
        initial=copy.deepcopy(data)
        allocate(5,data)
        self.assertEqual(data,initial)
        for t,d in [(-1,data),(True,data),(2,{"x":(False,2)}),(2,{"x":(2,-1)}),(1,{"a":(2.5,3)})]:
            with self.assertRaises(ValueError):
                allocate(t,d)
