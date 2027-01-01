"""Static bare forging regression checks; not a clearance or dynamic release gate."""
from __future__ import annotations

import importlib.util
import math
import unittest

from families.continental_big_bore import interfaces as I
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, SANDCAST_CRANK, D, REC, Values


class CrankshaftLayoutTest(unittest.TestCase):
    def test_nine_cheeks_and_paired_damper_hangers(self):
        bays = I.sandcast_crank_bays()
        self.assertEqual([(b.front_cylinder,b.rear_cylinder) for b in bays], [(6,5),(4,3),(2,1)])
        self.assertEqual(tuple(n for b in bays for n in b.cheek_numbers), tuple(range(9,0,-1)))
        self.assertEqual([b.cheek_numbers[1] for b in bays if b.cheek_numbers[1] in (2,5)], [5,2])
        self.assertEqual(len(I.main_lands()),5)
        self.assertEqual({k: v.status for k, v in SANDCAST_CRANK.items() if v.status != REC},
                         {"gear_screw_count": D})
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
    # Probe the rotated cutter axes from the outside in and check that the
    # provisional mouth never breaks through into an axial cavity.
    def port(x, y, z, radius, dy, dz):
        for sign in (-1, 1):
            for depth, metal in ((1., False), (c.port_depth+1., True)):
                r = sign*(radius-depth)
                probe(x, y+r*dy, z+r*dz, metal)

    for n, (aft, front) in enumerate(I.main_lands()):
        x = (aft+front)/2
        journal(x+5, 0., 0., s.main_journal_dia/2)
        if n >= 2:
            port(x, 0., 0., s.main_journal_dia/2, 1., 0.)
    for st in I.cylinders().values():
        y, z = st.crankpin_vec_yz
        journal(st.x+5, y, z, s.crankpin_dia/2)
        port(st.x, y, z, s.crankpin_dia/2, -z/s.crank_radius, y/s.crank_radius)
        probe(st.x, y+c.pin_bore/2+1, z, True)
        # Follow the full tube through both inclined cheek backs.
        for dx in range(-45, 46, 3):
            probe(st.x+dx, y, z, False)

        # At each end, a small gauge outside the ground diameter must
        # encounter the concave blend. A sharp junction fails this check.
        uy, uz = y/s.crank_radius, z/s.crank_radius
        for sign in (-1, 1):
            r = s.crankpin_dia/2 + .25
            probe(st.x + sign*(c.pin_width/2-.25), y+r*uy, z+r*uz, True)

    # The back of each outer cheek falls away toward the pin crown.
    # A full-thickness slab would pass the journal tests but fail here.
    for bay in I.sandcast_crank_bays():
        for n, face, sign in ((bay.front_cylinder, bay.front_main_aft, -1),
                              (bay.rear_cylinder, bay.rear_main_front, 1)):
            y, z = I.cylinders()[n].crankpin_vec_yz
            for depth, metal in ((4, False), (16, True)):
                probe(face+sign*depth, 1.36*y, 1.36*z, metal)

    # The six screw envelopes and single dowel seat must have separate walls
    # and closed ends. Check indexed locations independently of the generator.
    x = c.rear_stub_end
    probe(x+1, 0, 0, False)
    probe(x+c.rear_bore_depth+1, 0, 0, True)
    for deg in (*range(0, 360, 60), 30):
        a = math.radians(deg)
        y, z = c.gear_hole_circle/2*math.cos(a), c.gear_hole_circle/2*math.sin(a)
        probe(x+2, y, z, False)
        probe(x+c.gear_seat_depth+1, y, z, True)
        probe(x+2, .75*y, .75*z, True)
    for deg in (15, 45, 90, 150, 210, 270, 330):
        a = math.radians(deg)
        probe(x+2, c.gear_hole_circle/2*math.cos(a), c.gear_hole_circle/2*math.sin(a), True)
    forward, aft = I.main_lands()[:2]
    transfer = (forward[0]+aft[1])/2
    for z in (20, 24, 28):
        probe(transfer, 0, z, False)
        probe(transfer, 5, z, True)
    probe(forward[1]+c.thrust_width/2, c.thrust_od/2-1, 0, True)
    probe(forward[1]+c.thrust_width+2, c.thrust_od/2-1, 0, False)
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
    print("Forging: one valid solid; five main-contact bands, six hollow throws, indexed gear seats, transfer and journal mouths, six flange holes, eight reconstructed hanger openings.")


if __name__ == "__main__":
    unittest.main()
