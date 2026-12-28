"""Specification, coordinate-registration, and CAD validation tests for PA-28-181 Archer II (Issue #589)."""

from __future__ import annotations

import importlib.util
import math
import unittest
from pathlib import Path
from unittest import mock

from core.evidence import EvidenceStatus
from engines.lycoming_o360_a4m import interfaces as A4M_I
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_housing_datums as H
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    ALL_CLAIMS,
    PA28_AIRFRAME_DATUMS,
    PA28_BAFFLES,
    PA28_BLADE_STATIONS,
    PA28_COWLING,
    PA28_ENGINE_MOUNT,
    PA28_EXHAUST,
    PA28_FIREWALL,
    PA28_INDUCTION,
    PA28_OIL_COOLER,
    PA28_PLUMBING,
    PA28_PROPELLER,
)

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class PA28SpecAndDatumsTests(unittest.TestCase):
    def test_all_claims_have_evidence_status_and_source(self) -> None:
        self.assertGreaterEqual(len(ALL_CLAIMS), 100)
        for key, claim in ALL_CLAIMS.items():
            with self.subTest(key=key):
                self.assertIsInstance(claim.status, EvidenceStatus)
                self.assertTrue(claim.source.strip(), f"Missing source for {key}")

    def test_airframe_station_and_waterline_registration(self) -> None:
        """The firewall's upper edge (STA 48.60) sets the stations; STA 7.00 then falls between the cowling's lip and the
        propeller's blades, 35 mm ahead of the lip (an open disagreement, dossier 01, section 3)."""
        self.assertAlmostEqual(H.station_to_engine_x(48.60), PA28_COWLING["firewall_x"].value, places=3)
        nose = H.station_to_engine_x(PA28_AIRFRAME_DATUMS["prop_plane_sta_in"].value)
        self.assertGreater(nose, H.NOSE_X)
        self.assertLess(nose, H.NOSE_X + 45.0)
        self.assertAlmostEqual(H.wl_to_engine_z(40.00), 0.0, places=3)
        self.assertAlmostEqual(H.wl_to_engine_z(52.79), PA28_COWLING["firewall_top_z"].value, places=1)

        # TCDS 2A13 8-qt oil sump arm (STA 27.50) falls cleanly inside O-360-A4M sump envelope [-557, -309]
        oil_x = H.station_to_engine_x(PA28_AIRFRAME_DATUMS["oil_sump_arm_sta_in"].value)
        self.assertGreater(oil_x, -557.0)
        self.assertLess(oil_x, -309.0)

    def test_the_firewall_leans_with_its_lower_edge_forward(self) -> None:
        self.assertAlmostEqual(H.firewall_x_at(PA28_COWLING["firewall_top_z"].value), H.station_to_engine_x(48.60), places=6)
        self.assertAlmostEqual(H.firewall_x_at(PA28_COWLING["firewall_bot_z"].value), H.station_to_engine_x(44.50), places=6)
        self.assertAlmostEqual(math.degrees(H.FIREWALL_LEAN), 7.1, delta=0.1)
        foot, off = H.on_firewall(0.0, 0.0, -388.0), H.on_firewall(1.0, 0.0, -388.0)
        self.assertAlmostEqual(foot[0], H.firewall_x_at(foot[2]), places=6)
        self.assertAlmostEqual(math.dist(foot, off), 1.0, places=6)

    def test_documented_propeller_and_mount_constants(self) -> None:
        self.assertAlmostEqual(PA28_PROPELLER["prop_diameter"].value, 76.0 * 25.4, places=2)
        self.assertAlmostEqual(PA28_PROPELLER["prop_pitch"].value, 62.0 * 25.4, places=2)
        self.assertAlmostEqual(PA28_PROPELLER["bolt_circle"].value, 4.750 * 25.4, places=2)
        self.assertAlmostEqual(PA28_PROPELLER["bolt_dia"].value, 0.500 * 25.4, places=2)
        self.assertAlmostEqual(PA28_PROPELLER["spacer_t"].value, 1.250 * 25.4, places=2)
        self.assertAlmostEqual(PA28_BLADE_STATIONS[-1][0], 1.0, places=4)
        self.assertAlmostEqual(PA28_ENGINE_MOUNT["lord_bolt_dia"].value, (7.0 / 16.0) * 25.4, places=2)
        self.assertAlmostEqual(PA28_FIREWALL["mount_bolt_dia"].value, 0.375 * 25.4, places=2)
        self.assertAlmostEqual(PA28_OIL_COOLER["hose_od"].value, 19.0, places=2)

    def test_cowl_stations_monotonic_and_envelope_clear(self) -> None:
        xs = [st.x for st in H.COWL_STATIONS]
        self.assertEqual(xs, sorted(xs))
        self.assertAlmostEqual(xs[0], PA28_COWLING["firewall_x"].value, places=3)
        self.assertAlmostEqual(xs[-1], PA28_COWLING["nose_x"].value, places=3)
        self.assertGreater(PA28_COWLING["nose_collar_dia"].value, PA28_PROPELLER["spinner_base_dia"].value)
        self.assertGreater(PA28_COWLING["firewall_half_width"].value, 450.0)
        # Verify subsystem dicts are non-empty
        for grp in (PA28_BAFFLES, PA28_EXHAUST, PA28_INDUCTION, PA28_PLUMBING):
            self.assertGreater(len(grp), 0)

    def test_cowling_follows_pipers_archer_ii_outline(self) -> None:
        """Curves pass through what Piper prints: BL 16.60 behind the cheeks, the crown and half-width at the firewall."""
        self.assertAlmostEqual(H.interpolate_station(H.NOSE_X - 150.0).half_width, 16.60 * 25.4, delta=20.0)
        aft = H.interpolate_station(H.AFT_X)
        self.assertAlmostEqual(aft.top_z, H.wl_to_engine_z(52.79), places=1)
        self.assertAlmostEqual(aft.half_width, PA28_COWLING["firewall_half_width"].value, places=3)
        nose = H.COWL_STATIONS[-1]
        # the jaw is raked back: under the spinner's edge at the lip, at full depth only behind the tailpipes
        self.assertGreater(nose.bottom_z, -0.5 * PA28_PROPELLER["spinner_base_dia"].value)
        depths = [st.bottom_z for st in H.COWL_STATIONS]
        self.assertEqual(depths, sorted(depths))
        self.assertGreater(H.cowl_half_width_at(-60.0, 0.0), PA28_COWLING["inlet_end_y"].value + PA28_COWLING["inlet_end_r"].value)

    def test_mufflers_stay_inside_the_chin(self) -> None:
        r = 0.5 * PA28_EXHAUST["muffler_od"].value + PA28_EXHAUST["shroud_gap"].value
        for m in ("fwd", "aft"):
            x, z = PA28_EXHAUST[f"muffler_{m}_x"].value, PA28_EXHAUST[f"muffler_{m}_z"].value
            for deg in range(180, 361, 5):
                px, pz = x + r * math.cos(math.radians(deg)), z + r * math.sin(math.radians(deg))
                for y in (0.0, 120.0):
                    self.assertGreater(pz, H.cowl_lower_z(px, y) + 2.0, (m, deg, y))


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA28AirframeGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_installation as INST

        cls.airframe = INST.pa28_airframe_parts(include_cowling=True)

    def test_propeller_bolts_meet_the_flange_bushings(self) -> None:
        """The propeller turns with the crank: each bolt stands on a bushing at the angle the engine is built at."""
        import math

        from engines.lycoming_o360_a4m import interfaces as A4M_I
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_installation as INST

        turn = math.radians(A4M_I.CRANK_ROTATION_SIGN * INST.REST_CRANK_DEG)
        r = 0.5 * PA28_PROPELLER["bolt_circle"].value
        bolts = [lp.solid.center() for lp in self.airframe if "Prop_Bolt" in lp.solid.label]
        self.assertEqual(len(bolts), len(A4M_I.PROP_FLANGE_BUSHINGS))
        for bushing in A4M_I.PROP_FLANGE_BUSHINGS:
            clock = math.radians(bushing.clock_cw_from_pin1_deg)
            y0, z0 = -r * math.cos(clock), r * math.sin(clock)
            y, z = y0 * math.cos(turn) - z0 * math.sin(turn), y0 * math.sin(turn) + z0 * math.cos(turn)
            self.assertLess(min(math.hypot(b.Y - y, b.Z - z) for b in bolts), 0.05, bushing.loc)

    def test_all_pa28_airframe_subsystems_valid_roles_and_motion(self) -> None:
        from core.part_motion import stated_motion
        from core.part_roles import stated_role
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_installation as INST

        parts = self.airframe
        self.assertGreater(len(parts), 120)

        valid_layers = set(INST.LAYERS) | {INST.ROTATING}
        seen_labels: set[str] = set()
        prop_count = 0
        for lp in parts:
            s = lp.solid
            self.assertTrue(s.is_valid and s.volume > 0, f"Invalid solid: {s.label}")
            self.assertNotIn(s.label, seen_labels, f"Duplicate label: {s.label}")
            seen_labels.add(s.label)
            self.assertIn(lp.layer, valid_layers)
            self.assertIsNotNone(stated_role(s), f"Missing core.part_roles role on {s.label}")
            if s.label.startswith(INST.PREFIX_PROP):
                prop_count += 1
                m = stated_motion(s)
                self.assertIsNotNone(m, f"Missing crank motion on propeller part {s.label}")
                self.assertEqual(m.kind, "crank")

        self.assertGreaterEqual(prop_count, 10)
        # Dual 66894-03 mufflers, 5-bolt firewall mount pads, and 4x Lord J-9613-40 isolator stacks present
        self.assertEqual(sum(1 for lbl in seen_labels if "66894_03_Muffler" in lbl), 2)
        self.assertEqual(sum(1 for lbl in seen_labels if "65845_Mount_Pad_" in lbl), 5)
        self.assertEqual(sum(1 for lbl in seen_labels if "J9613_40_Lord_Fwd_" in lbl), 4)
        self.assertEqual(sum(1 for lbl in seen_labels if "J9613_40_Lord_Aft_" in lbl), 4)

    def test_the_engine_is_built_as_the_o360_a4m(self) -> None:
        """Each engine group takes its arguments; without them it builds the O-320-D2J's parts."""
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_installation as INST

        group = mock.Mock(return_value=[])
        with mock.patch.object(INST, "standalone_groups", return_value=[("fuel_pump", group, (30.0, INST.ENGINE_ID))]):
            INST.pa28_installation_parts(include_cowling=False)
        group.assert_called_once_with(30.0, INST.ENGINE_ID)
        root = Path(__file__).resolve().parent
        for script in ("bake_pa28_installation_story.py", "check_explode_paths.py", "render_pa28_review.py"):
            self.assertIn('cached_list(f"o360_a4m_{gname}", fn, *args)', (root / script).read_text(encoding="utf-8"), script)

    def test_the_fuel_hose_ends_on_the_pump_inlet(self) -> None:
        import build123d as bd

        from engines.lycoming_o320_e2d.subassemblies.fuel_pump import build_fuel_pump
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_induction_plumbing as IP

        lines = {s.label: s for s in IP.pa28_plumbing_components()}
        elbow, hose = lines["Fuel_Pump_Inlet_Elbow"], lines["PA28_Fuel_Supply_Firesleeved_Hose"]
        body = next(s for s in build_fuel_pump() if s.label.endswith("lower_body"))
        tip, out = IP.fuel_pump_inlet_port()
        self.assertLess(bd.Vertex(tip + out.cross(bd.Vector(1, 0, 0)).normalized() * 8.0).distance_to(body), 0.05)
        self.assertLess(elbow.distance_to(body), 0.5)
        self.assertLess(elbow.distance_to(hose), 0.5)
        self.assertGreater(hose.distance_to(body), 5.0)
        for part in (elbow, hose):
            shared = part.intersect(body)
            self.assertLess(sum(s.volume for s in shared.solids()) if shared else 0.0, 1.0, part.label)

    def test_the_cowling_is_an_archer_ii_face_with_its_fittings_on_the_skin(self) -> None:
        import build123d as bd

        from core.explode_paths import static_overlaps
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_exhaust as EX

        parts = {p.solid.label.removeprefix("Cowl__"): p.solid for p in self.airframe if p.solid.label.startswith("Cowl__")}
        halves = [parts["62922_02_Upper_Cowling"], parts["62988_05_Lower_Cowling"]]
        shared = lambda a, b: sum(s.volume for s in c.solids()) if (c := a.intersect(b)) else 0.0  # noqa: E731

        # spinner opening and inlets are one mouth: straight in at each inlet, and between it and the spinner, meets no skin
        for y, z in ((0.0, 0.0), (190.0, 20.0), (300.0, 16.0), (-190.0, 20.0), (-300.0, 16.0)):
            probe = bd.Solid.make_cylinder(4.0, 120.0, bd.Plane((H.NOSE_X - 100.0, y, z), z_dir=(1.0, 0.0, 0.0)))  # xyz-ok: straight in
            for half in halves:
                self.assertEqual(shared(half, probe), 0.0, (half.label, y, z))
        # nothing is sunk into the skin, and what is fastened to it touches it: moved 1 mm inward it would cut in
        self.assertEqual(static_overlaps(list(parts.items()), 60.0), [])
        fittings = {k: v for k, v in parts.items() if k.startswith(("65202", "65151", "MS35207"))}
        pressed = []
        for label, part in fittings.items():
            c = part.center()
            inward = bd.Vector(0.0, -0.8 if c.Y > 0 else 0.8, 0.6 if c.Z < -200.0 else 0.0)  # xyz-ok: towards the engine
            pressed.append((label, part.moved(bd.Location(inward))))
        cut = static_overlaps([(h.label.removeprefix("Cowl__"), h) for h in halves] + pressed, 1.0, confirm=False)
        self.assertEqual({b for a, b, _ in cut if a.startswith("629")}, set(fittings), "a fitting floats off the skin")
        # both tailpipes leave through the port side of the chin, just behind the nose, with 4 mm of air round them
        axes = EX.tailpipe_axes()
        self.assertEqual(len([s for s in EX.pa28_exhaust_components() if "Tailpipe" in s.label]), len(axes))
        for top, bottom in axes:
            self.assertGreater(bottom.Y, 90.0)
            self.assertGreater(bottom.X, H.NOSE_X - 0.35 * (H.NOSE_X - H.AFT_X))
            self.assertLess(bottom.Z, PA28_COWLING["tailpipe_fairing_z"].value - 15.0)
            air = bd.Solid.make_cylinder(0.5 * PA28_EXHAUST["tailpipe_od"].value + 4.0, (top - bottom).length, bd.Plane(bottom, z_dir=top - bottom))
            self.assertEqual(shared(halves[1], air), 0.0)

    def test_what_ends_on_the_firewall_meets_its_leaning_face(self) -> None:
        parts = {p.solid.label: p.solid for p in self.airframe}
        n = H.on_firewall(1.0, 0.0, 0.0), H.on_firewall(0.0, 0.0, 0.0)
        ahead = lambda v: (v.X - n[1][0]) * (n[0][0] - n[1][0]) + (v.Z - n[1][2]) * (n[0][2] - n[1][2])  # noqa: E731
        nearest = lambda label: min(ahead(v) for v in parts[label].vertices())  # noqa: E731
        for label in ("Cowl__62922_02_Upper_Cowling", "Cowl__62988_05_Lower_Cowling", "Firewall__65545_00_Cabin_Heat_Valve_Box",
                      "Firewall__PA28_Electric_Fuel_Boost_Pump", "Firewall__65845_Mount_Pad_upper_center"):
            self.assertAlmostEqual(nearest(label), 0.0, places=2, msg=label)
        self.assertAlmostEqual(max(ahead(v) for v in parts["Firewall__65845_05_Firewall_Stainless_Plate"].vertices()), 0.0, places=2)

    def test_exhaust_does_not_pierce_firewall(self) -> None:
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_exhaust as EX, pa28_firewall as FW

        exh = EX.pa28_exhaust_components()
        fw = FW.pa28_firewall_components()
        for e in exh:
            ebb = e.bounding_box()
            for f in fw:
                fbb = f.bounding_box()
                if ebb.max.X < fbb.min.X or ebb.min.X > fbb.max.X:
                    continue
                inter = e & f
                vol = inter.volume if inter else 0.0
                self.assertLess(vol, 0.05, f"Exhaust {e.label} pierces firewall {f.label} ({vol:.2f} mm^3)")


class ArcherIIISpecTests(unittest.TestCase):
    def test_every_number_has_evidence_and_a_source(self) -> None:
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import archer3_spec as A3

        self.assertGreater(len(A3.ALL_CLAIMS), 40)
        for key, claim in A3.ALL_CLAIMS.items():
            self.assertIsInstance(claim.status, EvidenceStatus, key)
            self.assertTrue(claim.source.strip(), key)

    def test_the_inlet_lip_is_the_skin_itself_and_fades_into_it(self) -> None:
        pull = H.ARCHER_III.pull
        top, out, bottom, inboard = pull.blend
        for dy, dz, end in ((0.0, 1.0, top), (1.0, 0.0, out), (0.0, -1.0, bottom), (-1.0, 0.0, inboard)):
            shares = [pull.share(pull.y + dy * r, pull.z + dz * r) for r in range(0, int(end) + 20, 2)]
            self.assertEqual(shares[0], 1.0)
            self.assertEqual(shares, sorted(shares, reverse=True))
            self.assertEqual(shares[-1], 0.0)
            self.assertLess(pull.share(pull.y + dy * (end - 5.0), pull.z + dz * (end - 5.0)), 0.01)  # no edge where it ends
        self.assertIsNone(H.ARCHER_II.pull)

    def test_a_hollow_parts_a_ridge_from_the_bulge_behind_each_inlet(self) -> None:
        shape = H.ARCHER_III
        for upper, x in ((True, -46.0), (True, -140.0), (True, -340.0), (False, -46.0), (False, -340.0), (False, -590.0)):
            rows = shape.valleys.upper if upper else shape.valleys.lower
            floor, half = (H._curve(tuple((r[0], r[k]) for r in rows), H.NOSE_X - x) for k in (1, 3))
            height = lambda y: shape.upper_z(x, y) if upper else -shape.lower_z(x, y)  # noqa: B023, E731
            for side in (1.0, -1.0):
                chord = 0.5 * (height(side * (floor - half)) + height(side * (floor + half)))
                self.assertLess(height(side * floor), chord, (upper, x, side))
        self.assertIsNone(H.ARCHER_II.valleys)

    def test_the_firewall_sheet_fits_its_own_cowling_and_holds_the_mount(self) -> None:
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.archer3_spec import ARCHER3_COWL_CURVES

        two, three = H.ARCHER_II.station(H.AFT_X), H.ARCHER_III.station(H.AFT_X)
        self.assertAlmostEqual(two.half_width, three.half_width, places=1)
        self.assertAlmostEqual(three.bottom_z, ARCHER3_COWL_CURVES["chin_z"][-1][1], places=1)
        for variant, shape in H.SHAPES.items():
            for name, (x, y, z) in H.firewall_mount_points(variant).items():
                self.assertLess(abs(y), shape.half_width_at(x, z) - 25.0, (variant, name))
                self.assertGreater(shape.upper_z(x, y), z + 25.0, name)
                self.assertLess(shape.lower_z(x, y), z - 25.0, name)


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class ArcherIIIGeometryTests(unittest.TestCase):
    """What the Archer III has instead of the Archer II's parts (research/03)."""

    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_installation as INST

        cls.parts = INST.pa28_airframe_parts(include_cowling=True, variant="archer3")
        cls.by = {p.solid.label: p.solid for p in cls.parts}

    def test_solids_are_valid_named_once_and_have_roles(self) -> None:
        from core.part_roles import stated_role

        self.assertEqual(len(self.by), len(self.parts))
        for label, s in self.by.items():
            self.assertTrue(s.is_valid and s.volume > 0, label)
            self.assertIsNotNone(stated_role(s), label)

    def test_no_archer_ii_part_is_left_in(self) -> None:
        for gone in ("Louver", "Landing_Light", "66894_03_Muffler", "Latch_Box", "62922_02", "62988_05", "65805_00", "18622_00"):
            self.assertEqual([k for k in self.by if gone in k], [], gone)
        self.assertEqual(sum(k.endswith("_Tailpipe") for k in self.by), 1)

    def test_the_inlets_are_round_holes_in_a_closed_nose(self) -> None:
        import build123d as bd

        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.archer3_spec import ARCHER3_COWLING as C3

        halves = [self.by["Cowl__83350_018_Upper_Cowling"], self.by["Cowl__83350_017_Lower_Cowling"]]
        halves += [s for k, s in self.by.items() if "Cream_Lower_Band" in k]
        shared = lambda a, b: sum(s.volume for s in c.solids()) if (c := a.intersect(b)) else 0.0  # noqa: E731

        def meets(y: float, z: float, r: float, x: float = -150.0) -> bool:
            probe = bd.Solid.make_cylinder(r, H.NOSE_X + 40.0 - x, bd.Plane((x, y, z), z_dir=(1.0, 0.0, 0.0)))  # xyz-ok: straight in
            return any(shared(h, probe) > 0.0 for h in halves)

        for side in (1.0, -1.0):
            y, z = side * C3["inlet_y"].value, C3["inlet_z"].value
            self.assertFalse(meets(y, z, C3["inlet_throat_r"].value - 1.0, C3["inlet_x"].value - C3["inlet_bell_len"].value - 4.0), "round and clear at the throat")
            self.assertFalse(meets(y, z + 35.0, 25.0), "open above the ramp")
            self.assertTrue(meets(y, z - 40.0, 5.0), "the ramp closes the duct's lower part")
            self.assertTrue(meets(side * 200.0, 0.0, 4.0), "the skin closes between the spinner and the inlet")

    def test_the_rocker_covers_stand_through_the_side_baffles(self) -> None:
        from engines.lycoming_o360_a4m import interfaces as A4M_I

        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_BAFFLES as B

        sheets = {"85485_002_LH_Side_Baffle_Front": A4M_I.X_CYL2, "85485_004_LH_Side_Baffle_Rear": A4M_I.X_CYL4,
                  "85485_014_RH_Side_Baffle_Front": A4M_I.X_CYL1, "85485_015_RH_Side_Baffle_Rear": A4M_I.X_CYL3}
        for name, x in sheets.items():
            sheet = self.by[f"Baffle__{name}"]
            box, y = sheet.bounding_box(), B["side_wrap_y"].value * (1.0 if "_LH_" in name else -1.0)
            self.assertLess(max(abs(box.min.Y), abs(box.max.Y)), 387.9, "behind the covers' gaskets")
            for dx, z, solid in ((0.0, 0.0, False), (60.0, 0.0, False), (-60.0, 0.0, False), (0.0, 87.5, False), (0.0, 112.0, True), (72.0, 40.0, True), (60.0, 80.0, True)):
                middle = (x + dx, y + math.copysign(0.5 * B["sheet_t"].value, y), z)  # xyz-ok: probes round the cylinder's axis
                self.assertEqual(sheet.is_inside(middle), solid, (name, dx, z))

    def test_the_tailpipe_leaves_through_the_notch(self) -> None:
        from core.explode_paths import static_overlaps

        names = ["Cowl__83350_017_Lower_Cowling", "Exhaust__85477_011_Tailpipe", "Exhaust__62230_003_Exhaust_Stack_Cyl1", "Exhaust__35300_002_Exhaust_Stack_Cyl2",
                 "Exhaust__85477_002_Muffler_Front", "Exhaust__65543_002_Heat_Shroud_Bottom"]
        self.assertEqual(static_overlaps([(n, self.by[n]) for n in names], 1.0), [])
        end = self.by["Exhaust__85477_011_Tailpipe"].bounding_box()
        self.assertLess(end.min.X, H.firewall_x_at(end.min.Z))
        self.assertLess(end.max.Y, 0.0)


if __name__ == "__main__":
    unittest.main()
