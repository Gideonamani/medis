"""Unit tests for core/fingerprint.py: compare and markdown (standard library), fingerprint itself when CAD is installed."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.fingerprint import compare, fingerprint_parts, markdown  # noqa: E402

HAS_CAD = importlib.util.find_spec("build123d") is not None


def fp(volume=1000.0, area=600.0, centroid=(0.0, 0.0, 0.0), box=(-5, -5, -5, 5, 5, 5), solids=1):
    return {"solids": solids, "volume": volume, "area": area, "centroid": list(centroid), "box": list(box)}


class CompareTests(unittest.TestCase):
    def test_identical_is_unchanged(self):
        report = compare({"a": fp(), "b": fp()}, {"a": fp(), "b": fp()})
        self.assertEqual(report.unchanged, 2)
        self.assertEqual(report.touched, 0)
        self.assertIn("No part moved or changed", markdown(report))

    def test_rounding_noise_is_not_a_change(self):
        report = compare({"a": fp()}, {"a": fp(volume=1000.0000004, centroid=(0.001, 0, 0))})
        self.assertEqual(report.unchanged, 1)

    def test_translation_is_a_move(self):
        report = compare({"a": fp()}, {"a": fp(centroid=(2.0, 0, 0), box=(-3, -5, -5, 7, 5, 5))})
        self.assertEqual([m.label for m in report.moved], ["a"])
        self.assertAlmostEqual(report.moved[0].distance, 2.0)
        self.assertEqual(report.changed, [])

    def test_turn_about_centroid_is_a_move(self):
        # same centroid, but the box changed: the part was turned
        report = compare({"a": fp(box=(-5, -5, -5, 5, 5, 5))}, {"a": fp(box=(-7, -3, -5, 7, 3, 5))})
        self.assertEqual([m.label for m in report.moved], ["a"])
        self.assertAlmostEqual(report.moved[0].box_shift, 2.0)

    def test_new_volume_is_a_change(self):
        report = compare({"a": fp()}, {"a": fp(volume=1100.0, area=640.0)})
        self.assertEqual([c.label for c in report.changed], ["a"])
        self.assertAlmostEqual(report.changed[0].volume_pct, 10.0)
        self.assertEqual(report.moved, [])

    def test_added_and_removed(self):
        report = compare({"a": fp(), "gone": fp()}, {"a": fp(), "new": fp()})
        self.assertEqual(report.added, ["new"])
        self.assertEqual(report.removed, ["gone"])
        text = markdown(report)
        self.assertIn("**Added:** `new`", text)
        self.assertIn("**Removed:** `gone`", text)

    def test_markdown_lists_the_largest_moves_first_and_caps_the_table(self):
        old = {f"p{k}": fp() for k in range(5)}
        new = {f"p{k}": fp(centroid=(float(k + 1), 0, 0), box=(-5 + k + 1, -5, -5, 5 + k + 1, 5, 5)) for k in range(5)}
        report = compare(old, new)
        self.assertEqual([m.label for m in report.moved], ["p4", "p3", "p2", "p1", "p0"])
        text = markdown(report, limit=2)
        self.assertIn("5 of 5 parts differ", text)
        self.assertIn("… and 3 more", text)
        self.assertLess(text.index("`p4`"), text.index("`p3`"))

    def test_to_dict_round_trips_through_json(self):
        import json

        report = compare({"a": fp(), "b": fp()}, {"a": fp(centroid=(1, 0, 0)), "b": fp(volume=2000.0)})
        payload = json.loads(json.dumps(report.to_dict()))
        self.assertEqual(payload["moved"][0]["label"], "a")
        self.assertEqual(payload["changed"][0]["label"], "b")


class FingerprintPartsTests(unittest.TestCase):
    def test_duplicate_labels_are_numbered(self):
        class Fake:
            def __init__(self, label):
                self.label = label

        import core.fingerprint as F

        real = F.fingerprint
        F.fingerprint = lambda shape: fp()
        try:
            out = fingerprint_parts([Fake("bolt"), Fake("bolt"), Fake(None)])
        finally:
            F.fingerprint = real
        self.assertEqual(list(out), ["bolt", "bolt#2", "unlabelled_0002"])


@unittest.skipUnless(HAS_CAD, "build123d not installed")
class FingerprintGeometryTests(unittest.TestCase):
    def test_box_fingerprint_and_a_real_move(self):
        import build123d as bd

        from core.fingerprint import fingerprint

        box = bd.Box(10, 20, 30)
        box.label = "block"
        a = fingerprint(box)
        self.assertAlmostEqual(a["volume"], 6000.0, places=3)
        self.assertAlmostEqual(a["area"], 2200.0, places=3)
        self.assertEqual(a["centroid"], [0.0, 0.0, 0.0])
        moved = box.moved(bd.Location((3, 0, 0)))
        moved.label = "block"
        report = compare(fingerprint_parts([box]), fingerprint_parts([moved]))
        self.assertEqual([m.label for m in report.moved], ["block"])
        self.assertAlmostEqual(report.moved[0].shift[0], 3.0)


class PullRequestReportTests(unittest.TestCase):
    def test_updated_snapshot_cannot_hide_pr_impact(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from scripts import change_report as report

        def snapshot(parts):
            return json.dumps({"schema": report.SCHEMA, "crank_deg": 30, "parts": parts})

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            baseline = root / "fingerprints.json"
            current = {"part": fp(volume=1200)}
            baseline.write_text(snapshot(current))
            with (patch.object(report, "REPO", root), patch.object(report, "BASELINE", baseline),
                  patch.object(report, "build_parts", return_value=[]),
                  patch.object(report, "fingerprint_parts", return_value=current),
                  patch.object(report, "pr_base_file", return_value=snapshot({"part": fp()})),
                  patch.dict(report.os.environ, {"GITHUB_STEP_SUMMARY": ""}), patch("builtins.print")):
                self.assertEqual(report.main(["--out", folder]), 0)
            payload = json.loads((root / "change_report.json").read_text())
            self.assertEqual(len(payload["changed"]), 1)
            self.assertEqual(payload["submitted_snapshot"]["changed"], [])
            summary = (root / "change_report.md").read_text()
            self.assertIn("PR impact", summary)
            self.assertIn("Submitted snapshot consistency", summary)


if __name__ == "__main__":
    unittest.main()
