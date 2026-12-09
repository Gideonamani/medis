"""Fast unit tests for core/assembly_audit.py (MEDIS 6-gate discrepancy detector)."""

from __future__ import annotations

import unittest

try:
    import numpy as np
    from scipy.spatial import cKDTree
    from core.assembly_audit import (
        BomRule,
        FlangeAlignmentRule,
        KinematicRule,
        MeshNode,
        PairContactRule,
        audit_gate1_bom,
        audit_gate1_solid_validity,
        audit_gate2_grounding,
        audit_gate3_interfaces,
        audit_gate5_kinematics,
    )
    HAS_MESH_DEPS = True
except ImportError:
    HAS_MESH_DEPS = False


def _bar_mesh(name: str, angle_deg: float):
    rad = np.radians(angle_deg)
    c, s = np.cos(rad), np.sin(rad)
    local = np.array([[x, y, 0.0] for x in np.linspace(-30, 30, 13) for y in (-4.0, 0.0, 4.0)], dtype=np.float64)
    rot = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    pts = local @ rot.T
    return MeshNode(name, pts, pts.min(axis=0), pts.max(axis=0), cKDTree(pts))


def _cube_mesh(name: str, center: tuple[float, float, float], half: float = 10.0):
    cx, cy, cz = center
    pts = np.array(
        [
            [cx + sx * half, cy + sy * half, cz + sz * half]
            for sx in (-1, 0, 1)
            for sy in (-1, 0, 1)
            for sz in (-1, 0, 1)
        ],
        dtype=np.float64,
    )
    return MeshNode(name, pts, pts.min(axis=0), pts.max(axis=0), cKDTree(pts))


@unittest.skipUnless(HAS_MESH_DEPS, "numpy/scipy required for mesh assembly audit tests (runs in CI/cad)")
class TestMedisAssemblyAudit(unittest.TestCase):
    def test_gate1_catches_missing_bom_item(self) -> None:
        rules = [
            BomRule("crankcase", r"crankcase", min_count=2),
            BomRule("starter", r"starter_motor", min_count=1),
        ]
        res_fail = audit_gate1_bom(["Crankcase_Left", "Crankcase_Right"], rules)
        self.assertFalse(res_fail.passed)
        self.assertIn("starter", res_fail.failures[0])

        res_ok = audit_gate1_bom(["Crankcase_Left", "Crankcase_Right", "MZ_starter_motor"], rules)
        self.assertTrue(res_ok.passed)

    def test_gate2_catches_floating_part_and_ungrounded_bracket(self) -> None:
        def subsys(n: str) -> str:
            return n.split("_")[0].lower()

        meshes = {
            "Crankcase_Left": _cube_mesh("Crankcase_Left", (0, 0, 0), 20.0),
            "Sump_Body": _cube_mesh("Sump_Body", (0, 0, -40), 20.0),       # touches Crankcase at Z=-20
            "Harness_Wire": _cube_mesh("Harness_Wire", (0, 0, 40), 20.0),  # touches Crankcase at Z=+20
            "Support_Stay": _cube_mesh("Support_Stay", (0, 0, 75), 16.0),  # touches Harness only, not Crankcase!
            "Carb_Lever": _cube_mesh("Carb_Lever", (0, 200, 0), 5.0),      # completely floating!
        }
        res = audit_gate2_grounding(meshes, root_pattern=r"Crankcase_Left", contact_tol_mm=3.0, subsystem_fn=subsys)
        self.assertFalse(res.passed)
        joined = "\n".join(res.failures)
        self.assertIn("FLOATING part Carb_Lever", joined)
        self.assertIn("UNDER-GROUNDED support Support_Stay", joined)

    def test_gate3_catches_disconnected_surface_pair(self) -> None:
        meshes = {
            "Plug_1": _cube_mesh("Plug_1", (0, 0, 0), 5.0),
            "Elbow_1": _cube_mesh("Elbow_1", (0, 0, 20.0), 5.0),  # 10 mm surface gap
        }
        res = audit_gate3_interfaces(meshes, [PairContactRule("plug_elbow", r"Plug_1", r"Elbow_1", max_gap_mm=2.0)])
        self.assertFalse(res.passed)
        self.assertIn("10.00 mm", res.failures[0])

    def test_gate5_catches_prop_hub_piston_drift(self) -> None:
        meshes = {
            "PistonRod_Cyl1__piston_body": _cube_mesh("PistonRod_Cyl1__piston_body", (0.0, 0.0, 0.0), 20.0),
        }
        res = audit_gate5_kinematics(
            meshes,
            [KinematicRule("Cyl1 piston", r"PistonRod_Cyl1__piston", expected_x=-180.0, bank_sign=-1)],
        )
        self.assertFalse(res.passed)
        self.assertGreaterEqual(len(res.failures), 2)


    def test_gate3_catches_mirrored_flange_clocking(self) -> None:
        meshes = {
            "Gasket_1": _bar_mesh("Gasket_1", 112.0),
            "Flange_1": _bar_mesh("Flange_1", 68.0),  # 44 deg mirror flip!
        }
        rule = FlangeAlignmentRule("intake_1", r"Flange_1", r"Gasket_1", plane_axes=(0, 1), max_angle_err_deg=3.0)
        res = audit_gate3_interfaces(meshes, [], flange_rules=[rule])
        self.assertFalse(res.passed)
        self.assertIn("44.0°", res.failures[0])


    def test_gate1_solid_validity_names_invalid_and_empty_parts(self) -> None:
        class Size:
            def __init__(self, x, y, z):
                self.X, self.Y, self.Z = x, y, z

        class Box:
            def __init__(self, size):
                self.size = Size(*size)

        class Part:
            def __init__(self, label, valid=True, volume=10.0, size=(1, 2, 3)):
                self.label, self.is_valid, self.volume, self._size = label, valid, volume, size

            def bounding_box(self):
                return Box(self._size)

        good = audit_gate1_solid_validity([Part("a"), Part("b")])
        self.assertTrue(good.passed)
        bad = audit_gate1_solid_validity([
            Part("ok"), Part("Cylinder_1__rocker_2", valid=False), Part("empty", volume=0.0), Part("flat", size=(1, 0, 3)),
        ])
        self.assertFalse(bad.passed)
        self.assertEqual(bad.metrics["invalid"], 1)
        self.assertEqual(bad.metrics["failed"], 3)
        self.assertIn("Cylinder_1__rocker_2: is_valid False", bad.failures[0])


if __name__ == "__main__":
    unittest.main()
