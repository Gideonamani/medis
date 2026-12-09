"""scripts/audit_mesh_cache.py: a cached part reads back as the full GLB would, and only changed parts re-mesh."""

from __future__ import annotations

import importlib.util
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
class AuditMeshCacheTest(unittest.TestCase):
    def setUp(self) -> None:
        import build123d as bd

        from scripts import audit_mesh_cache as M

        self.bd, self.M = bd, M
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        p = mock.patch.dict(os.environ, {"CAD_GEOMETRY_CACHE_DIR": str(self.root / "cache"), "CAD_GEOMETRY_CACHE": "1"})
        p.start()
        self.addCleanup(p.stop)

    def _parts(self, x: float = 0.0):
        bd = self.bd
        a = bd.Solid.make_box(10, 20, 40).moved(bd.Pos(100 + x, -200, 300) * bd.Rot(Z=20))
        a.label, a.color = "box_a", bd.Color(1, 0, 0)
        b = bd.Solid.make_cylinder(6, 30).moved(bd.Pos(-50, 10, 0))
        b.label, b.color = "cyl_b", bd.Color(0, 0, 1)
        return [a, b]

    def test_meshes_match_a_full_glb_and_hit_on_rerun(self) -> None:
        from core.assembly_audit import load_glb_meshes_mm
        from scripts.cad_component_exports import export_component

        bd = self.bd
        parts = self._parts()
        first, s1 = self.M.reopened_meshes(parts)
        self.assertEqual((s1["hits"], s1["misses"]), (0, 2))
        export_component(bd.Compound(label="full", children=parts), self.root, "t", "full")
        full = load_glb_meshes_mm(self.root / "t_full.glb")
        for label in ("box_a", "cyl_b"):
            for a, b in ((first[label].lo_mm, full[label].lo_mm), (first[label].hi_mm, full[label].hi_mm)):
                self.assertTrue(all(abs(u - v) < 1e-6 for u, v in zip(a, b)), (label, a, b))
            self.assertEqual(first[label].verts_mm.shape, full[label].verts_mm.shape)
        again, s2 = self.M.reopened_meshes(self._parts())
        self.assertEqual((s2["hits"], s2["misses"]), (2, 0))
        self.assertTrue((again["box_a"].verts_mm == first["box_a"].verts_mm).all())

    def test_only_the_moved_part_is_meshed_again(self) -> None:
        self.M.reopened_meshes(self._parts())
        moved, stats = self.M.reopened_meshes(self._parts(x=0.5))
        self.assertEqual(stats["miss_labels"], ["box_a"])
        self.assertAlmostEqual(float(moved["box_a"].lo_mm[0]) - 0.5, float(self.M.reopened_meshes(self._parts())[0]["box_a"].lo_mm[0]), 5)

    def test_disabled_cache_meshes_everything(self) -> None:
        self.M.reopened_meshes(self._parts())
        with mock.patch.dict(os.environ, {"CAD_GEOMETRY_CACHE": "0"}):
            _, stats = self.M.reopened_meshes(self._parts())
        self.assertEqual(stats["hits"], 0)

    def test_prune_keeps_only_used_entries(self) -> None:
        self.M.reopened_meshes(self._parts())
        used: set[str] = set()
        self.M.reopened_meshes(self._parts(x=1.0), used=used)
        self.assertEqual(self.M.prune(used), 1)  # the old box_a entry
        self.assertEqual(len(list(self.M.mesh_dir().glob("*.npz"))), 2)


if __name__ == "__main__":
    unittest.main()
