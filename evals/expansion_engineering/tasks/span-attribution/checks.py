import copy
import unittest
from trace_report import attribute


def s(i,p,a,b,lane="cpu",label="work"):
    return dict(id=i,parent=p,start=a,end=b,lane=lane,label=label)


class TraceTests(unittest.TestCase):
    def test_union_of_sibling_spans(self):
        rows=[s("b","r",3,8),s("c","r",7,9),s("a","r",1,6),s("r",None,0,10)]
        self.assertEqual(attribute(iter(rows)),({"r":(10,2),"a":(5,5),"b":(5,5),"c":(2,2)},{"work":14}))

    def test_async_extent_and_nested(self):
        rows=[s("g","a",6,9,"gpu","gpu"),s("a","r",4,11,"gpu","gpu"),s("r",None,0,5)]
        self.assertEqual(attribute(rows),({"r":(5,5),"a":(7,4),"g":(3,3)},{"work":5,"gpu":7}))

    def test_direct_parent_only_and_roots(self):
        rows=[s("root",None,0,12),s("independent",None,1,11),s("child","root",2,8),s("leaf","child",4,6)]
        snapshot=copy.deepcopy(rows)
        by_id, by_label=attribute(rows)
        self.assertEqual(by_id,{"root":(12,6),"independent":(10,10),"child":(6,4),"leaf":(2,2)})
        self.assertEqual(by_label,{"work":22})
        self.assertEqual(rows,snapshot)

    def test_touching_zero_and_empty(self):
        rows=[s("r",None,1,9),s("x","r",2,4),s("y","r",4,6),s("z","r",9,9)]
        self.assertEqual(attribute(rows)[0]["r"],(8,4))
        self.assertEqual(attribute([]),({},{}))

    def test_cycles_and_missing_parents(self):
        for rows in [[s("a","b",0,2),s("b","a",0,2)],[s("a","a",0,0)],[s("a","absent",0,1)]]:
            with self.assertRaises(ValueError):
                attribute(rows)

    def test_invalid_duplicate_extents(self):
        for rows in [[s("a",None,1,0)],[s("a",None,0,1),s("a",None,0,2)],
                     [s("a",None,1,5),s("b","a",0,4)],[s("a",None,1,5),s("b","a",5,6)]]:
            with self.assertRaises(ValueError):
                attribute(rows)
