import unittest
from fractions import Fraction
from moments import PairStats


def build(rows):
    s=PairStats()
    for row in rows:
        s.add(*row)
    return s


def exact(rows,ddof):
    n=sum(w for x,y,w in rows)
    x=sum(Fraction(a*w,n) for a,b,w in rows)
    y=sum(Fraction(b*w,n) for a,b,w in rows)
    return (n,x,y,*(sum(z*w for z,w in items)/(n-ddof) for items in [
        [((a-x)**2,w) for a,b,w in rows],[((b-y)**2,w) for a,b,w in rows],
        [((a-x)*(b-y),w) for a,b,w in rows]]))


class StatsTests(unittest.TestCase):
    def check(self,actual,expected,atol=1e-7):
        self.assertEqual(actual[0],expected[0])
        for i,(a,b) in enumerate(zip(actual[1:],expected[1:])):
            self.assertAlmostEqual(a,float(b),delta=max(atol,2e-15*abs(float(b))))

    def test_empty_singleton(self):
        s=PairStats()
        self.assertEqual(s.result(),(0,None,None,None,None,None))
        s.add(3,4)
        self.assertEqual(s.result(),(1,3,4,None,None,None))
        self.assertEqual(s.result(0),(1,3,4,0,0,0))

    def test_frequency_and_ddof(self):
        rows=[(2,-4,3),(9,3,4),(-2,10,1)]
        for ddof in [0,1]:
            self.check(build(rows).result(ddof),exact(rows,ddof))

    def test_offset_stability(self):
        d=10**12
        rows=[(d+v,-d+2*v+(v%3),w) for v,w in [(1,2),(4,5),(-4,2),(3,4),(0,1)]]
        self.check(build(rows).result(),exact(rows,1),atol=0.001)

    def test_cross_shard_and_self_merge(self):
        left=[(4,3,3),(1,-8,2)]
        right=[(91,-20,4),(-40,28,2)]
        a,b=build(left),build(right)
        before=b.result()
        a.merge(b)
        self.check(a.result(),exact(left+right,1))
        self.assertEqual(b.result(),before)
        a.merge(a)
        self.check(a.result(),exact((left+right)*2,1))

    def test_large_weights_and_identity(self):
        rows=[(3,2,10**9),(-2,7,4)]
        a=PairStats()
        a.merge(build(rows))
        a.merge(PairStats())
        a.add(3,99,0)
        self.check(a.result(),exact(rows,1))

    def test_validation_before_mutation(self):
        s=build([(3,4,2)])
        before=s.result()
        for row in [(3,4,-1),(1,2,True),(3,2,1.5),(float("nan"),2,1),(1,float("inf"),1)]:
            with self.assertRaises(ValueError):
                s.add(*row)
            self.assertEqual(s.result(),before)
        with self.assertRaises(ValueError):
            s.result(2)
