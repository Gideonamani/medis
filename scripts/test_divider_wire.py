"""Offline geometry, clearance, locking-direction and export regressions (#135, #262)."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class DividerWire(unittest.TestCase):
    def test_locking_direction_and_reversed_failure(self):
        """Every fastener must receive a CW tightening torque (tau_z < 0), and reversed fails."""
        from engines.lycoming_io320_b1a.subassemblies import fuel_distribution as fd

        for pair_idx, (ia, ie) in enumerate(fd.WIRE_PAIRS, 1):
            anchor_xy = fd.SCREW_LOCATIONS[ia]
            end_xy = fd.SCREW_LOCATIONS[ie]
            routing = fd.pair_routing_points(anchor_xy, end_xy, fd.COVER_HOLE_Z)
            ta = fd.locking_torque_z(anchor_xy, routing["anchor_attach"], routing["anchor_pull"])
            te = fd.locking_torque_z(end_xy, routing["end_attach"], routing["end_pull"])
            self.assertLess(ta, -1.0, f"pair {pair_idx} anchor not pulled CW")
            self.assertLess(te, -1.0, f"pair {pair_idx} end not pulled CW")

            # Deliberately reversed routing (flipped attach side across center) must fail CW check.
            rev_anchor = (
                2 * anchor_xy[0] - routing["anchor_attach"][0],
                2 * anchor_xy[1] - routing["anchor_attach"][1],
            )
            rev_end = (
                2 * end_xy[0] - routing["end_attach"][0],
                2 * end_xy[1] - routing["end_attach"][1],
            )
            ta_rev = fd.locking_torque_z(anchor_xy, rev_anchor, routing["anchor_pull"])
            te_rev = fd.locking_torque_z(end_xy, rev_end, routing["end_pull"])
            self.assertGreater(ta_rev, 0.0, "reversed anchor case must produce CCW torque")
            self.assertGreater(te_rev, 0.0, "reversed end case must produce CCW torque")

    def test_clearance_validity_continuity_and_export(self):
        """Check solid validity, zero intersections, exploded lift, and triangle budget."""
        import build123d as bd
        from engines.lycoming_io320_b1a.subassemblies import fuel_distribution as fd

        dist = fd.build_distribution(False)
        by_label = {c.label: c for c in dist.children}
        wires = [by_label[f"cover_safety_wire_{i}"] for i in (1, 2)]
        screws = [by_label[f"cap_screw_and_washer_{i}"] for i in (1, 2, 3, 4)]
        cover = by_label["domed_cover"]
        outlets = [by_label[f"divider_outlet_{i}"] for i in (1, 2, 3, 4)]

        for i, wire in enumerate(wires, 1):
            solids = wire.solids()
            self.assertGreater(len(solids), 0)
            for solid in solids:
                self.assertTrue(solid.is_valid, f"wire {i} contains invalid solid")
                self.assertGreater(solid.volume, 0)
            # Zero solid intersections against drilled screw heads, cover, and outlet fittings.
            for name, other in [
                *((f"screw_{j}", sc) for j, sc in enumerate(screws, 1)),
                ("domed_cover", cover),
                *((f"outlet_{j}", o) for j, o in enumerate(outlets, 1)),
            ]:
                ov = wire.intersect(other)
                vol = sum(s.volume for s in (ov.solids() if ov else []))
                self.assertLessEqual(vol, 0.001, f"wire {i} intersects {name} by {vol:.4f} mm^3")

        ov_pair = wires[0].intersect(wires[1])
        vol_pair = sum(s.volume for s in (ov_pair.solids() if ov_pair else []))
        self.assertLessEqual(vol_pair, 0.001, f"wire pairs intersect by {vol_pair:.4f} mm^3")

        # Routing continuity: wire spans cover both screw centers with drilled-hole pins present.
        for (ia, ie), wire in zip(fd.WIRE_PAIRS, wires):
            bb = wire.bounding_box()
            for idx in (ia, ie):
                sx, sy = fd.SCREW_LOCATIONS[idx]
                self.assertLess(bb.min.X, sx - 2.0)
                self.assertGreater(bb.max.X, sx + 2.0)
                self.assertLess(bb.min.Y, sy - 2.0)
                self.assertGreater(bb.max.Y, sy + 2.0)

        # Exploded view lifts screws and wires together by exactly 26 mm.
        exploded = fd.build_distribution(True)
        ex_by_label = {c.label: c for c in exploded.children}
        for i in (1, 2):
            dz = ex_by_label[f"cover_safety_wire_{i}"].bounding_box().min.Z - wires[i - 1].bounding_box().min.Z
            self.assertAlmostEqual(dz, 26.0, places=3)

        # GLB mesh budget: both complete pairs combined must stay below PR #261's 60,896 triangles.
        with tempfile.TemporaryDirectory() as out:
            file = Path(out) / "pairs.glb"
            self.assertTrue(bd.export_gltf(bd.Compound(wires), file, binary=True, linear_deflection=.13))
            data = file.read_bytes()
            doc = json.loads(data[20:20 + int.from_bytes(data[12:16], "little")])
            triangles = sum(doc["accessors"][p["indices"]]["count"] // 3
                            for mesh in doc["meshes"] for p in mesh["primitives"])
            self.assertGreater(triangles, 0)
            self.assertLess(triangles, 60896)
