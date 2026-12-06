import json
import unittest
from windows import Windows


class WindowTests(unittest.TestCase):
    def test_edges_and_negative_time(self):
        w=Windows(10)
        for i,t in enumerate([-11,-10,-1,0,9,10]):
            self.assertTrue(w.ingest(str(i),"a",t,1))
        self.assertEqual(w.advance(0),[(-20,"a",1,1),(-10,"a",2,2)])
        self.assertEqual(w.advance(10),[(0,"a",2,2)])

    def test_open_older_than_watermark(self):
        w=Windows(10)
        w.advance(13)
        self.assertTrue(w.ingest("id","x",10,4))
        self.assertFalse(w.ingest("late","x",9,-8))
        self.assertEqual(w.advance(20),[(10,"x",1,4)])

    def test_conflict_and_retention(self):
        w=Windows(4)
        self.assertTrue(w.ingest("a","x",1,5))
        self.assertFalse(w.ingest("a","x",1,5))
        with self.assertRaises(ValueError):
            w.ingest("a","q",5,11)
        self.assertEqual(w.advance(4),[(0,"x",1,5)])
        self.assertTrue(w.ingest("a","q",5,11))
        self.assertFalse(w.ingest("a","z",1,9))
        self.assertEqual(w.advance(8),[(4,"q",1,11)])

    def test_order_and_backwards(self):
        w=Windows(5)
        for i,(k,t) in enumerate([("b",6),("z",1),("a",7),("a",0)]):
            w.ingest(str(i),k,t,i)
        w.advance(4)
        with self.assertRaises(ValueError):
            w.advance(3)
        self.assertEqual(w.advance(10),[(0,"a",1,3),(0,"z",1,1),(5,"a",1,2),(5,"b",1,0)])
        self.assertEqual(w.advance(10),[])

    def test_independent_json_resume(self):
        w=Windows(8)
        w.ingest("a","x",2,4)
        w.advance(3)
        snap=w.snapshot()
        w.ingest("b","x",1,3)
        r=Windows.restore(json.loads(json.dumps(snap)))
        self.assertFalse(r.ingest("a","x",2,4))
        self.assertTrue(r.ingest("c","x",2,9))
        with self.assertRaises(ValueError):
            r.advance(2)
        self.assertEqual(r.advance(8),[(0,"x",2,13)])
        self.assertEqual(w.advance(8),[(0,"x",2,7)])

    def test_width_validation(self):
        for x in [0,-4,1.5,True]:
            with self.assertRaises(ValueError):
                Windows(x)
