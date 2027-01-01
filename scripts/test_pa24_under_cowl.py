"""What bolts on under the PA-24-250 cowling: exhaust, baffles, oil cooler, air box, air hoses and ignition leads (research/04 and 05)."""

from __future__ import annotations

import importlib.util
import math
import unittest

HAS_CAD = importlib.util.find_spec("build123d") is not None
if HAS_CAD:
    import build123d as bd
    import numpy as np
    from core import castings as C
    from core.boolean_guard import guarded
    from core.part_roles import stated_role
    from engines.lycoming_o540_a1d5 import interfaces as I
    from engines.lycoming_o540_a1d5.assemblies.standalone_engine import bare_cylinder
    from families.lycoming_parallel_valve import cylinder_assembly as CA
    from families.lycoming_parallel_valve.o540 import accessory_housing as AH
    from families.lycoming_parallel_valve.wide_deck import housing_stations_six as HS
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import (
        pa24_air_hoses as HO,
        pa24_airbox as AB,
        pa24_baffles as BF,
        pa24_exhaust as EX,
        pa24_housing_datums as H,
        pa24_ignition_leads as IL,
        pa24_lines as PL,
        pa24_oil_cooler as OC,
        pa24_pump_shroud as PS,
    )
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_installation import UNDER_COWL
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import STACKS_SEEN

# Fig. 26A, 27A, 28 and 24A for serial 24-3307 (research/00_groundwork.md): part number and how many separate solids carry it.
NUMBERS = {
    "Exhaust__": {"21664-02": 1, "24543-00": 1, "756-777": 2, "23159-00": 1, "23489-00": 1, "21580-00": 1, "14235-08": 2, "24474-00": 2,
                  "21685-04": 1, "21685-02": 1, "21686-02": 1, "22020-00": 1, "21167-00": 1, "21194-02": 1},
    "Baffles__": {"21535-00": 1, "21513-00": 1, "21533-00": 1, "21530-00": 1, "21512-00": 1, "21532-00": 1, "22291-00": 1, "21579-00": 1,
                  "21514-00": 1, "21139-12": 1, "21138-00": 1, "14513-02": 2},
    "OilCooler__": {"18622-00": 1, "21184-00": 1, "21182-00": 1, "21183-00": 1},
    "AirBox__": {"21943-05": 2, "460632": 2, "16559-00": 1},
    # Fig. 13B items 2, 3, 8, 9, 9a, 21 and 72; Fig. 24A items 34 and 44
    "AirHoses__": {"22502-18": 1, "10525-19": 1, "10525-76": 3, "10525-84": 1, "22502-05": 1, "10525-60": 1, "21932-00": 2, "22502-21": 1},
    "PumpShroud__": {"23107-00": 4, "STD-1882": 2},  # Fig. 30B item 69: sheet, tab and two riveted washers, with the pump's own screws
    # Lycoming's harness bag 01P19762-4-17: each lead with its end, each clip with its cushion, twelve straps
    "IgnitionLeads__": {"67U20612": 12, "67U20609": 12, "LW-16266-25-44": 4, "LW-14060": 4, "LW-16266-25-25": 4, "LW-16266-10-75": 2, "76734": 12, "STD-1874": 6},
}


def _dry(at: bd.Vector, way: bd.Vector, reach: float, dia: float, part: bd.Solid) -> bool:
    """Whether a thin rod from `at` along `way` meets no metal of `part`."""
    hit = C.cyl_along(at, at + way * reach, dia).intersect(part)
    return hit is None or sum(s.volume for s in hit.solids()) < 0.01


def _rings(part: bd.Solid, z: float, near: bd.BoundBox) -> list[tuple[float, float, float]]:
    """Middle (x, y) and diameter of every full circle of `part` lying flat at height `z`, within 15 mm of `near`."""
    out = set()
    for e in part.edges().filter_by(bd.GeomType.CIRCLE):
        c = e.arc_center
        flat = e.is_closed and abs(e.bounding_box().size.Z) < 0.01 and abs(c.Z - z) < 0.05
        if flat and near.min.X - 15 < c.X < near.max.X + 15 and near.min.Y - 15 < c.Y < near.max.Y + 15:
            out.add((round(c.X, 3), round(c.Y, 3), round(2 * e.radius, 3)))
    return sorted(out)


@unittest.skipUnless(HAS_CAD, "needs the CAD toolchain")
class UnderCowlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.parts = {prefix: guarded()(build)() for prefix, _layer, build in UNDER_COWL}

    def one(self, prefix: str, start: str) -> bd.Solid:
        found = [p for p in self.parts[prefix] if p.label.startswith(start)]
        self.assertEqual(len(found), 1, start)
        return found[0]

    def test_every_part_is_sound_named_and_roled(self) -> None:
        for prefix, parts in self.parts.items():
            labels = [p.label for p in parts]
            self.assertEqual(len(labels), len(set(labels)))
            for p in parts:
                self.assertTrue(p.is_valid and p.volume > 0, p.label)
                self.assertEqual(len(p.solids()), 1, p.label)
                self.assertIsNotNone(stated_role(p), p.label)

    def test_part_numbers_are_those_of_this_serial(self) -> None:
        for prefix, wanted in NUMBERS.items():
            labels = [p.label for p in self.parts[prefix]]
            for number, count in wanted.items():
                self.assertEqual(sum(label.startswith(number) for label in labels), count, f"{prefix}{number}")

    def test_each_stack_is_open_from_every_port_to_the_muffler(self) -> None:
        for side, start in ((1, "21664-02"), (-1, "24543-00")):
            stack = self.one("Exhaust__", start)
            for n in EX.BANKS[side]:
                face = EX.port(n)[0]
                self.assertAlmostEqual(stack.bounding_box().max.Z, face.Z, delta=0.05)
                self.assertTrue(_dry(face + bd.Vector(0, 0, 1), bd.Vector(0, 0, -1), 18.0, 30.0, stack), f"port {n} is blocked")
                line = EX.collector_wire(side) if n == EX.BANKS[side][0] else EX.riser_wire(n)
                for k in range(1, 20):
                    self.assertFalse(stack.is_inside(line @ (k / 20)), f"port {n}: metal on the pipe's centre line")

    def test_the_risers_drop_and_sweep_as_photos_a2_and_a3_show_them(self) -> None:
        """N8266P (#682, F33). Measured across each sight line, from about 40 mm below the ports down. The ports themselves read 15 to 35 mm
        off in these photographs, as do the engine's own intake pipes, so nothing nearer to them is asked for. Riser 5 gets more room: on our engine the end of plug lead B5 stands where the
        photograph has the pipe."""
        for side, (eye, seen) in STACKS_SEEN.items():
            for n, points in seen.items():
                line = EX.collector_wire(side) if n == EX.BANKS[side][0] else EX.riser_wire(n)
                run = np.array([[*(line @ (k / 300))] for k in range(301)]) - np.array(eye)
                for at in points:
                    ray = np.array(at, float) - np.array(eye)
                    ray /= np.linalg.norm(ray)
                    miss = float(np.linalg.norm(run - np.outer(run @ ray, ray), axis=1).min())
                    self.assertLess(miss, 36.0 if n == 5 else 25.0, f"cylinder {n}: the pipe is not where the photograph has it at {at}")
                corners = [e.radius for e in line.edges() if e.geom_type == bd.GeomType.CIRCLE]
                self.assertGreater(min(corners), 1.2 * EX._v("riser_od"), f"cylinder {n}: bend too tight for a tube")

    def test_each_stack_flange_sits_on_the_engines_own_gasket_and_studs(self) -> None:
        """Measured on the engine's solids, not on `EX.port`, so the stack can't agree with its own mistake (#682, F32)."""
        leaves = {p.label: p for p in bare_cylinder()}  # the engine places these same solids with the pose used below
        gasket, studs = leaves["exhaust_port_gasket"], [leaves[f"exhaust_pad_stud_{k}"] for k in (1, 2)]
        for side, start in ((1, "21664-02"), (-1, "24543-00")):
            stack = self.one("Exhaust__", start)
            for n in EX.BANKS[side]:
                pose = CA.cylinder_mount_pose(I.CYLINDERS[n])
                seat = pose * gasket
                box = seat.bounding_box()
                self.assertAlmostEqual(stack.bounding_box().max.Z, box.min.Z, delta=0.05, msg=f"cylinder {n}: flange face off the gasket")
                rings = _rings(stack, box.min.Z, box)
                bore = [r for r in rings if r[2] > 25.0]
                self.assertEqual(len(bore), 1, f"cylinder {n}: one bore in the flange's face")
                port = min((r for r in _rings(seat, box.min.Z, box) if r[2] > 25.0), key=lambda r: r[2])
                self.assertLess(math.dist(bore[0][:2], port[:2]), 0.1, f"cylinder {n}: bore off the port")
                self.assertGreater(bore[0][2], port[2], f"cylinder {n}: the flange covers part of the port")
                for stud in studs:
                    at = (pose * stud).center()
                    hole = min((r for r in rings if r[2] < 15.0), key=lambda r: math.dist(r[:2], (at.X, at.Y)))
                    self.assertLess(math.dist(hole[:2], (at.X, at.Y)), 0.1, f"cylinder {n}: a stud is not in its hole")

    def test_one_tail_pipe_low_on_the_left_leaves_through_the_lower_exit(self) -> None:
        tail = self.one("Exhaust__", "21580-00")
        low = tail.bounding_box().min
        end = H.world_point_to_airframe(tuple(EX.tail_points()[-1]))
        self.assertGreater(low.Y, 100.0)
        self.assertLess(low.Z, H.cowl_lower_z_at(max(end[0], 1.0), end[1]))

    def test_side_sheets_stand_between_head_and_cover_and_end_with_the_covers(self) -> None:
        """Photos A2 and A3: the sheets end level with the foot of the rocker covers and show no head round them."""
        for start in ("21535-00", "21513-00", "21533-00", "21530-00", "21512-00", "21532-00"):
            box = self.one("Baffles__", start).bounding_box()
            y = sorted((abs(box.min.Y), abs(box.max.Y)))
            self.assertGreater(y[0], 384.0, start)
            self.assertLess(y[1], 389.3, start)
        for start in ("21513-00", "21512-00", "21533-00", "21532-00"):
            self.assertAlmostEqual(self.one("Baffles__", start).bounding_box().min.Z, -46.0, delta=8.0, msg=start)

    def test_cooler_sees_the_air_through_the_baffle(self) -> None:
        """The windows in the front piece and the plate line up with the cooler."""
        plane = OC.plate_plane()
        for start, prefix in (("21139-12", "Baffles__"), ("21184-00", "OilCooler__")):
            sheet = self.one(prefix, start)
            for u in (-0.42, 0.0, 0.42):
                for w in (-0.38, 0.0, 0.38):
                    at = plane.from_local_coords((u * OC.OC["window_w"].value, w * OC.OC["window_h"].value, 80.0))
                    self.assertTrue(_dry(at, plane.z_dir * -1.0, 84.0, 4.0, sheet), f"{start} covers the cooler at {u}, {w}")

    def test_air_box_joins_filter_and_carburetor(self) -> None:
        box = self.one("AirBox__", "21943-05_Carburetor_Air_Box")
        at = AB.throat()
        flange = C.cyl_z(at.Z - 30.0, at.Z + 30.0, 80.0, at.X, at.Y).intersect(box)
        self.assertAlmostEqual(max(s.bounding_box().max.Z for s in flange.solids()), at.Z, delta=0.05)
        self.assertTrue(_dry(at + bd.Vector(0, 0, 1), bd.Vector(0, 0, -1), 40.0, 55.0, box), "the carburetor's inlet is closed")
        end, way, dia = AB.heat_spigot()
        self.assertTrue(_dry(end + way, way * -1.0, 45.0, dia - 8.0, box), "the hot air inlet is closed")
        inlet = AB.filter_plane(AB.AB["filter_depth"].value + 1.0)
        turn = inlet.origin + inlet.z_dir * 30.0
        mid = bd.Vector(AB.AB["box_x_fwd"].value, 0.0, (AB.AB["base_z"].value + AB.AB["top_z"].value) / 2)
        self.assertTrue(_dry(inlet.origin, inlet.z_dir, 30.0, 20.0, box), "the coupling is closed")
        self.assertTrue(_dry(turn, (mid - turn).normalized(), (mid - turn).length, 20.0, box), "the duct from the filter is closed")

    def test_air_hoses_join_their_spigots_and_do_not_kink(self) -> None:
        for name, hose in HO.HOSES.items():
            solid = self.one("AirHoses__", hose.part)
            line, last = HO.curve(HO.ports()[hose.start], HO.ports()[hose.end], HO.HOSE_POINTS[name])
            t = np.linspace(0.0, last, 300)
            d1, d2 = line(t, 1), line(t, 2)
            bend = np.linalg.norm(d1, axis=1) ** 3 / np.maximum(np.linalg.norm(np.cross(d1, d2), axis=1), 1e-9)
            self.assertGreater(bend.min(), 0.95 * HO.outside_diameter(name), f"{name} kinks")
            for tip, way, od in (HO.ports()[hose.start], HO.ports()[hose.end]):
                way = way.normalized()
                # Open where the spigot ends, and rubber all round it.
                self.assertTrue(_dry(tip - way * 5.0, way, 10.0, od, solid), f"{name} does not go over its spigot")
                ring = C.cyl_along(tip - way * 5.0, tip - way * 1.0, HO.outside_diameter(name) - 2.8).intersect(solid)
                self.assertGreater(sum(s.volume for s in ring.solids()), 0.8 * np.pi * od * 1.6 * 4.0, name)

    def test_air_hoses_are_about_as_long_as_piper_cuts_them(self) -> None:
        for name, hose in HO.HOSES.items():
            if hose.catalogue_mm:
                self.assertAlmostEqual(HO.length(HO.centreline(name)), hose.catalogue_mm, delta=0.22 * hose.catalogue_mm, msg=name)

    def test_right_hoses_run_where_photo_a2_shows_them(self) -> None:
        """Each place is where the line of sight through the middle of the hose crosses that Y (N8266P)."""
        for name, y, x, z in (("fresh_right", -380.0, -915.0, 22.0), ("heat_right", -340.0, -847.0, -84.0)):
            line = HO.centreline(name)
            gap = float(np.linalg.norm(line - (x, y, z), axis=1).min())
            self.assertLess(gap, 35.0, name)

    def test_the_shroud_is_open_at_all_five_connections(self) -> None:
        shroud = self.one("Exhaust__", "23489-00")
        for name, (tip, way, od) in EX.shroud_spigots().items():
            self.assertTrue(_dry(tip + way, -way, 24.0, od - 4.0, shroud), f"{name} is blocked")

    def test_the_fuel_pump_shroud_hangs_on_the_pumps_screws_and_passes_its_ports(self) -> None:
        shroud = next(p for p in self.parts["PumpShroud__"] if p.label == "23107-00_Fuel_Pump_Shroud")
        screws = [p for p in self.parts["PumpShroud__"] if p.label.startswith("STD-1882")]
        self.assertEqual(len(screws), 2)
        aft = bd.Vector(-1, 0, 0)  # xyz-ok: a direction
        for screw in screws:
            middle = screw.center()
            seat = bd.Vector(PS.frame().origin.X, middle.Y, middle.Z)
            self.assertTrue(_dry(seat - aft * 3.0, aft, 10.0, 9.5, shroud), "a lug's hole is off its screw")
            self.assertFalse(_dry(seat - aft * 3.0, aft, 10.0, 13.0, shroud), "no lug under a screw")
        for port, way in ((PL.PUMP_IN, PL.PUMP_WAY * -1.0), (PL.PUMP_OUT, PL.PUMP_WAY)):
            self.assertTrue(_dry(port - way * 6.0, way, 14.0, 14.0, shroud), "a fuel port is covered")
        tip, way, od = PS.spigot()
        self.assertTrue(_dry(tip + way, -way, 45.0, od - 4.0, shroud), "the air inlet is blocked")

    def test_the_blast_tube_starts_at_an_open_tube_in_the_left_rear_baffle(self) -> None:
        tip, way, od = BF.blast_port()
        self.assertTrue(_dry(tip + way, -way, BF.BLAST_LEN + 10.0, od - 4.0, self.one("Baffles__", "22291-00")))

    def test_each_magneto_fires_its_own_banks_top_plugs_and_the_others_lower_ones(self) -> None:
        self.assertEqual(sorted((lead.cylinder, lead.upper) for lead in IL.leads()), [(n, up) for n in range(1, 7) for up in (False, True)])
        for lead in IL.leads():
            bank = -1 if lead.cylinder % 2 else 1
            self.assertEqual(lead.magneto, bank if lead.upper else -bank, lead.tag)
            outlet = IL.HR.world(lead.magneto, IL.HR.outlet(lead.magneto, lead.cylinder))
            self.assertLess(np.linalg.norm(lead.points[0] - outlet), 0.1, f"{lead.tag} is not in its place in the cap")
            tip, axis = IL._plug(lead.cylinder, lead.upper)
            self.assertLess(np.linalg.norm(lead.points[-1] - tip - (axis * IL._v("elbow_reach") if lead.upper else 0)), 6.0, f"{lead.tag} is not at its plug")

    def test_ignition_leads_do_not_touch_or_kink(self) -> None:
        lines = [(lead.tag, lead.samples(2.0)[0]) for lead in IL.leads()]
        for i, (tag, line) in enumerate(lines):
            self.assertGreater(IL.bends(line).min(), 15.0, f"{tag} kinks")
            for other, points in lines[:i]:
                gap = min(float(np.linalg.norm(points - p, axis=1).min()) for p in line)
                self.assertGreater(gap, IL.HR.LEAD_OD, f"{tag} runs into {other}")

    def test_lower_leads_run_where_photo_a2_shows_them(self) -> None:
        """Their clips under the right rocker covers, and the bundle behind the engine (N8266P)."""
        lines = np.vstack([lead.points for lead in IL.leads()])
        for x, y, z in ((-595.0, -405.0, -21.0), (-351.0, -405.0, -46.0), (-177.0, -405.0, -40.0), (-826.0, -250.0, -27.0)):  # xyz-ok: read from photo A2
            self.assertLess(float(np.linalg.norm(lines - (x, y, z), axis=1).min()), 35.0, (x, y, z))

    def test_the_bare_engines_leads_come_off_and_its_magneto_caps_stay(self) -> None:
        for label in ("Ignition__67U20612_Lead_T1", "Ignition__72815_Bracket_Right_2", "Ignition__STD-1874_Rocker_Box_Screw_cyl_5_3", "Cylinder5__cover_screw_5_STD-1925"):
            self.assertTrue(IL.replaces(label), label)
        for label in ("Ignition__67U20612_cap", "Ignition__67U20612_ferrule_1", "Ignition__REM40E_cyl_1_upper_shell", "Cylinder5__cover_screw_6_STD-1925"):
            self.assertFalse(IL.replaces(label), label)

    def test_seals_reach_the_cowling(self) -> None:
        for side, word in ((1, "Left"), (-1, "Right")):
            seal = self.one("Baffles__", f"Seal_Strip_{word}_Side")
            for x in (-250.0, -400.0, -550.0):
                cut = seal.intersect(bd.Pos(x, 0, 0) * bd.Box(2.0, 1200.0, 1200.0))
                top = max((v.center() for s in cut.solids() for v in s.vertices()), key=lambda p: p.Z)
                self.assertLess(BF.roof(x, top.Y) - top.Z, 6.0, f"{word} seal stands off the cowl at x {x}")
            rear, sheet = self.one("Baffles__", f"Seal_Strip_{word}_Rear"), self.one("Baffles__", "22291-00" if side > 0 else "21579-00")
            self.assertLess(rear.distance_to(seal), 0.1, f"{word} seal is open at the rear corner")
            for y in (245.0, 300.0, 365.0):  # from beside the engine's mount bracket out to the corner
                slab = bd.Pos(0, side * y, 0) * bd.Box(4000.0, 2.0, 1200.0)
                top, bare = (max((v.center() for s in part.intersect(slab).solids() for v in s.vertices()), key=lambda p: p.Z) for part in (rear, sheet))
                self.assertLess(BF.roof(top.X, top.Y) - top.Z, 6.0, f"{word} rear seal stands off the cowl at y {y}")
                self.assertGreater(top.Z, bare.Z + 15.0, f"{word} rear sheet is bare at y {y}")


if __name__ == "__main__":
    unittest.main()
