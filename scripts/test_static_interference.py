"""A failed volume calculation must not clear a static pair (#315)."""

import importlib.util
import unittest
from unittest.mock import Mock, patch


@unittest.skipUnless(importlib.util.find_spec("numpy") and importlib.util.find_spec("scipy"),
                     "requires numpy and scipy")
class StaticInterference(unittest.TestCase):
    def measure(self, estimate=20, exact=12, **options):
        from core import explode_paths as paths

        # Isolate the volume decisions after the bounding boxes and samples meet.
        a, b = Mock(), Mock()
        a.intersect.return_value.solids.return_value = [Mock(volume=exact)]
        if isinstance(exact, Exception):
            a.intersect.side_effect = exact
        box = (paths.np.zeros(3), paths.np.ones(3))
        with patch.object(paths, "_box", return_value=box), patch.object(paths, "PartSamples"), \
                patch.object(paths, "Pair", return_value=Mock(base=estimate)):
            return paths.static_overlaps([("stack", a), ("sump", b)], **options)

    def test_failed_confirmation_names_pair(self):
        for exact in (RuntimeError("kernel failure"), float("nan"), float("inf")):
            with self.subTest(exact=exact), self.assertRaisesRegex(ValueError, "stack.*sump"):
                self.measure(exact=exact)

    def test_invalid_estimate_can_be_resolved_by_exact_check(self):
        self.assertEqual(self.measure(estimate=float("nan")), [("stack", "sump", 12)])

    def test_no_confirmation_or_invalid_threshold(self):
        with self.assertRaisesRegex(ValueError, "stack.*sump"):
            self.measure(estimate=float("inf"), confirm=False)
        for threshold in (-1, float("nan"), float("inf")):
            with self.assertRaisesRegex(ValueError, "min_mm3"):
                self.measure(min_mm3=threshold)

    def test_confirmed_noise_and_real_contact(self):
        self.assertEqual(self.measure(exact=0), [])
        self.assertEqual(self.measure(exact=1), [])
        self.assertEqual(self.measure(), [("stack", "sump", 12)])
