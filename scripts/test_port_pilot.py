"""Plan item 9, the port pilot: the O-320-D2J crankcase and accessory housing publish ports, and consumers follow them.

Pure Python (no CAD kernel). The CAD half of the proof, a rebuilt engine compared part by part with the committed
baseline, is `scripts/prove_port_pilot.py`.
"""

from __future__ import annotations

import math
import unittest

from core.ports import check_mate
from engines.lycoming_o320_d2j import interfaces as I, ports as P


class PortPilotTest(unittest.TestCase):
    def test_ports_reproduce_todays_registers(self) -> None:
        for got, want in zip(P.magneto_mounts_yzc(), I.MAGNETO_MOUNTS_YZC, strict=True):
            for g, w in zip(got, want, strict=True):
                self.assertAlmostEqual(g, w, places=9)
        self.assertAlmostEqual(P.magneto_pad_x(), I.X_ACCESSORY_BACK - P.MAGNETO_PAD_STANDOFF, places=9)
        self.assertAlmostEqual(P.magneto_tower_x(), P.magneto_pad_x() - 95.0, places=9)

    def test_standard_ignition_banks(self) -> None:
        left = {(2, True), (4, True), (1, False), (3, False)}
        sockets = set()
        for n in range(1, 5):
            for upper in (True, False):
                socket = P.socket_center(n, upper)
                self.assertEqual(socket[1] > 0, (n, upper) in left)
                sockets.add(socket)
        self.assertEqual(len(sockets), 8)

    def test_housing_seats_on_crankcase_face(self) -> None:
        case = P.crankcase()
        housing = P.installed_housing()
        report = check_mate(case.port("accessory_face"), housing.port("case_face"))
        self.assertTrue(report.ok())
        self.assertTrue(report.hole_count_matches)
        self.assertAlmostEqual(report.worst_hole_mm, 0.0, places=6)  # the bolt circles register
        self.assertTrue(housing.placement.is_close(P.accessory_housing().placement))  # as built: no move

    def test_crankcase_face_carries_the_housing_bolts(self) -> None:
        holes = P.crankcase().port("accessory_face").world_holes()
        self.assertEqual(len(holes), len(I.ACCESSORY_CASE_BOLT_YZ))
        for (x, y, z), (wy, wz) in zip(holes, I.ACCESSORY_CASE_BOLT_YZ, strict=True):
            self.assertAlmostEqual(x, I.X_CRANKCASE_REAR, places=9)
            self.assertAlmostEqual(y, wy, places=9)
            self.assertAlmostEqual(z, wz, places=9)

    def test_magneto_studs_sit_at_register_clock_plus_minus_90(self) -> None:
        for side, (y, z, clock) in zip(("left", "right"), P.magneto_mounts_yzc(), strict=True):
            studs = P.magneto_pad(side).world_holes()
            want = [(43.0 * math.sin(math.radians(a)), 43.0 * math.cos(math.radians(a))) for a in (clock + 90, clock + 270)]
            for (_, sy, sz), (dy, dz) in zip(studs, want, strict=True):
                self.assertAlmostEqual(sy - y, dy, places=6)
                self.assertAlmostEqual(sz - z, dz, places=6)

    def test_register_offset_reaches_every_consumer_value(self) -> None:
        base = P.magneto_mounts_yzc()
        base_shift = [P.register_shift(i) for i in (0, 1)]
        base_feet = {b: P.harness_clamp_anchor(f"rail_{b}").point for b in ("R", "L")}
        with P.port_params(magneto_register_offset=(1.5, 3.0)):
            moved = P.magneto_mounts_yzc()
            for (y0, z0, c0), (y1, z1, c1) in zip(base, moved, strict=True):
                self.assertAlmostEqual(y1 - y0, 1.5, places=9)
                self.assertAlmostEqual(z1 - z0, 3.0, places=9)
                self.assertAlmostEqual(c1, c0, places=9)
            for i in (0, 1):
                dy, dz = P.register_shift(i)
                self.assertAlmostEqual(dy - base_shift[i][0], 1.5, places=9)
                self.assertAlmostEqual(dz - base_shift[i][1], 3.0, places=9)
            # The crankcase did not change, so its anchors stay put.
            for tag, foot in base_feet.items():
                self.assertEqual(P.harness_clamp_anchor(f"rail_{tag}").point, foot)
        self.assertEqual(P.magneto_mounts_yzc(), base)  # the override is undone

    def test_no_consumer_reads_the_register_directly(self) -> None:
        """Consumers go through ports.py; only interfaces.py and ports.py may name the register tuples."""
        from pathlib import Path

        repo = Path(__file__).resolve().parents[1]
        allowed = {repo / "engines/lycoming_o320_d2j/interfaces.py", repo / "engines/lycoming_o320_d2j/ports.py"}
        offenders = []
        for root in ("engines/lycoming_o320_d2j", "powerplants/c172p_17274010_lycoming_o320_d2j"):
            for path in (repo / root).rglob("*.py"):
                if path in allowed:
                    continue
                text = path.read_text(encoding="utf-8")
                if "MAGNETO_MOUNTS_YZC" in text or "X_ACCESSORY_BACK - 78.2" in text:
                    offenders.append(str(path.relative_to(repo)))
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
