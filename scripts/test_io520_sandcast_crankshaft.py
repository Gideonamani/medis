"""Static bare forging regression checks; not a clearance or dynamic release gate."""
from __future__ import annotations

import importlib.util
import math
import unittest

from families.continental_big_bore import interfaces as I
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, SANDCAST_CRANK, REC, Values


class CrankshaftLayoutTest(unittest.TestCase):
    def test_nine_cheeks_and_paired_damper_hangers(self):
        bays = I.sandcast_crank_bays()
        self.assertEqual([(b.front_cylinder,b.rear_cylinder) for b in bays], [(6,5),(4,3),(2,1)])
        self.assertEqual(tuple(n for b in bays for n in b.cheek_numbers), tuple(range(9,0,-1)))
        self.assertEqual([b.cheek_numbers[1] for b in bays if b.cheek_numbers[1] in (2,5)], [5,2])
        self.assertEqual(len(I.main_lands()),5)
        self.assertTrue(all(claim.status == REC for claim in SANDCAST_CRANK.values()))
        c = Values(SANDCAST_CRANK, "review")
        stations = I.cylinders()
        for b in bays:
            f,r = stations[b.front_cylinder],stations[b.rear_cylinder]
            self.assertGreater(b.front_main_aft, f.x+c.pin_width/2)
            self.assertGreater(f.x-c.pin_width/2,r.x+c.pin_width/2)
            self.assertGreater(r.x-c.pin_width/2,b.rear_main_front)
            self.assertAlmostEqual(math.hypot(*f.crankpin_vec_yz),50.8, places=6)
            self.assertAlmostEqual(math.hypot(*r.crankpin_vec_yz),50.8, places=6)


@unittest.skipUnless(importlib.util.find_spec("build123d") and importlib.util.find_spec("cad"), "requires CAD toolchain")
class CrankshaftGeometryTest(unittest.TestCase):
    def test_actual_shape(self):
        from families.continental_big_bore.crankshaft import build_crankshaft
        check_forging(build_crankshaft())


def check_forging(body):
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.gp import gp_Pnt
    from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
    from families.continental_big_bore.crankshaft import _blade_centres
    s = Values(CONTINENTAL_520_CORE, "core")
    c = Values(SANDCAST_CRANK, "review")
    assert len(body.solids()) == 1 and body.volume > 0 and body.is_valid
    assert BRepCheck_Analyzer(body.wrapped).IsValid()
    classifier = BRepClass3d_SolidClassifier(body.wrapped)
    def probe(x,y,z,metal):
        classifier.Perform(gp_Pnt(x,y,z),1e-6)
        assert classifier.State() == (TopAbs_IN if metal else TopAbs_OUT), (x,y,z,metal)
    def journal(x,y,z,r):
        for angle in range(0,360,45):
            a = math.radians(angle)
            for ro,metal in ((r-.1,True),(r+.1,False)):
                probe(x,y+ro*math.cos(a),z+ro*math.sin(a),metal)
    for aft,front in I.main_lands():
        journal((aft+front)/2,0.,0.,s.main_journal_dia/2)
    for st in I.cylinders().values():
        journal(st.x,*st.crankpin_vec_yz,s.crankpin_dia/2)
    f = (I.X_PROP_FLANGE_BACK+I.X_PROP_FLANGE_FRONT)/2
    for k in range(6):
        a = k*math.pi/3
        r = s.prop_bolt_circle_dia/2
        probe(f,r*math.cos(a),r*math.sin(a),False)
        a+=math.pi/6
        probe(f,r*math.cos(a),r*math.sin(a),True)
    probe(f,0,0,False)
    probe(f,c.nose_bore/2+1,0,True)
    for b in I.sandcast_crank_bays():
        if b.cheek_numbers[1] not in (2,5):
            continue
        fc,rc=I.cylinders()[b.front_cylinder],I.cylinders()[b.rear_cylinder]
        x=(fc.x+rc.x)/2
        for pair in _blade_centres(fc.crankpin_vec_yz):
            for y,z in pair:
                probe(x,y,z,False)
                r=math.hypot(y,z)
                off=(c.hanger_opening_dia/2+1)/r
                probe(x,y*(1+off),z*(1+off),True)
    print("Forging: one valid solid; five main-contact bands, six actual crankpins, six flange holes, eight reconstructed hanger openings.")


if __name__ == "__main__":
    unittest.main()
