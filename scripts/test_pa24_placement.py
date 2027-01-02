"""The engine stays put and the whole airframe moves as one when its distance changes (PA-24-250, issue #682).

One test with its own CI check: it builds the airframe three times and poses every pair of parts twice, which takes as long as
all other tests of the installation together.
"""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path
from unittest import mock

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA24PlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as INST

        cls.by_label = {lp.solid.label: lp.solid for lp in INST.pa24_airframe_parts(include_shock_mounts=True)}

    def test_engine_is_built_at_zero_deg_and_placement_moves_all_installation_solids(self) -> None:
        """Verify ALL airframe solids (firewall, mount, 36 shock parts, cowling) move rigidly through airframe_placement()."""
        from core.explode_paths import static_overlaps
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as INST

        group = mock.Mock(return_value=[])
        with mock.patch.object(INST, "standalone_groups", return_value=[("crankcase", group, ())]):
            INST.pa24_installation_parts(include_engine=True)
        group.assert_called_once_with()

        # Test both 1,070 mm (+50 mm shift) and 1,170 mm (-50 mm shift): airframe shifts rigidly, crankshaft-mounted prop stays put
        for target_d, expected_dx in ((1070.0, 50.0), (1170.0, -50.0)):
            shifted_p = H.AirframePlacement(firewall_to_crank_face_mm=target_d)
            shifted_map = {
                lp.solid.label: lp.solid
                for lp in INST.pa24_airframe_parts(placement=shifted_p, include_shock_mounts=True)
            }
            self.assertEqual(set(shifted_map), set(self.by_label))
            airframe_only: list[tuple[str, object]] = []
            for lbl, base_sol in self.by_label.items():
                sh_sol = shifted_map[lbl]
                self.assertAlmostEqual(sh_sol.volume, base_sol.volume, delta=max(0.5, 1e-4 * base_sol.volume), msg=lbl)
                want_dx = 0.0 if lbl.startswith("Propeller__") else expected_dx
                dx = sh_sol.bounding_box().min.X - base_sol.bounding_box().min.X
                self.assertAlmostEqual(dx, want_dx, places=3, msg=f"{lbl} did not move by {want_dx} mm (got {dx:.3f})")
                dy = sh_sol.bounding_box().min.Y - base_sol.bounding_box().min.Y
                dz = sh_sol.bounding_box().min.Z - base_sol.bounding_box().min.Z
                self.assertAlmostEqual(dy, 0.0, places=3, msg=lbl)
                self.assertAlmostEqual(dz, 0.0, places=3, msg=lbl)
                if not lbl.startswith("Propeller__"):
                    airframe_only.append((lbl, sh_sol))
            # Zero internal overlap among all shifted airframe solids (firewall + mount + shocks + cowling)
            self.assertEqual(static_overlaps(airframe_only, 1.0), [], f"Airframe internal overlap at D={target_d}")

        # Renderer caches the O-540-A1D5 groups by name
        render_src = (Path(__file__).resolve().parent / "render_pa24_review.py").read_text(encoding="utf-8")
        self.assertIn('cached_list(f"o540_a1d5_{gname}", fn, *args)', render_src)


if __name__ == "__main__":
    unittest.main()
