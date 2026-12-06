import copy
import unittest
from profiles import resolve
from layers import apply_layer


DEL={"$delete":True}


class ProfileTests(unittest.TestCase):
    def test_diamond_applies_ancestor_once(self):
        p={"base":{"values":{"v":"base","drop":1}},
           "left":{"parents":["base"],"values":{"v":"left","drop":DEL}},
           "right":{"parents":["base"],"values":{"r":2}},
           "end":{"parents":["left","right"],"values":{"e":3}}}
        self.assertEqual(resolve(p,"end"),{"v":"left","r":2,"e":3})

    def test_order_and_last_override(self):
        p={"a":{"values":{"v":"a","sub":{"a":1,"old":0}}},"b":{"values":{"v":"b","sub":{"b":1}}},
           "mix":{"parents":["b","a"],"values":{"sub":{"z":3}}}}
        out=resolve(p,"mix",{"sub":{"a":DEL,"old":None}})
        self.assertEqual(out,{"v":"a","sub":{"b":1,"old":None,"z":3}})

    def test_markers_on_new_and_replaced_subtrees(self):
        result=apply_layer({"n":7,"saved":{"x":1}},{"n":{"old":DEL,"v":True},"new":{"x":DEL},
                  "absent":DEL,"saved":{},"literal":{"$delete":1},"seq":[DEL]})
        self.assertEqual(result,{"n":{"v":True},"new":{},"saved":{"x":1},"literal":{"$delete":1},"seq":[DEL]})

    def test_null_and_list_replacement(self):
        self.assertEqual(apply_layer({"a":1,"b":{"n":3}},{"a":None,"b":[1,2]}),{"a":None,"b":[1,2]})

    def test_inputs_do_not_alias_return(self):
        p={"root":{"values":{"a":[{"nested":[]}],"sent":{"x":[1]}}}}
        overrides={"new":{"v":[8]}}
        before=(copy.deepcopy(p),copy.deepcopy(overrides))
        x=resolve(p,"root",overrides)
        x["a"][0]["nested"].append(4)
        x["sent"]["x"].clear()
        x["new"]["v"].append(8)
        self.assertEqual((p,overrides),before)
        base={"x":[{"q":[]}]}
        out=apply_layer(base,{})
        out["x"][0]["q"].append(5)
        self.assertEqual(base,{"x":[{"q":[]}]})

    def test_reachable_failures_only(self):
        p={"good":{"values":{"ok":1}},"bad":{"parents":["x"]},"x":{"parents":["bad"]},
           "missing":{"parents":["unknown"]}}
        self.assertEqual(resolve(p,"good"),{"ok":1})
        for name in ["bad","x","absent","missing"]:
            with self.assertRaises(ValueError):
                resolve(p,name)
