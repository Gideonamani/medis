"""Unit tests for scripts/check_coordinates.py (standard library only)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import check_coordinates as C  # noqa: E402


class LiteralTripleTests(unittest.TestCase):
    def test_counts_tuples_lists_and_vector_calls(self):
        source = (
            "A = (1.0, -2.5, 3)\n"
            "B = [10, 20, 30]\n"
            "C = bd.Vector(4, 5, -6)\n"
            "D = Location(7.0, 8.0, 9.0)\n"
        )
        self.assertEqual([line for line, _ in C.literal_triples(source)], [1, 2, 3, 4])

    def test_ignores_zero_triples_names_and_other_lengths(self):
        source = (
            "ORIGIN = (0, 0, 0)\n"
            "P = (x, 2.0, 3.0)\n"
            "Q = (1.0, 2.0)\n"
            "R = (1.0, 2.0, 3.0, 4.0)\n"
            "S = color(0.2, 0.3, 0.4)\n"
            "T = (True, 1, 2)\n"
        )
        self.assertEqual(C.literal_triples(source), [])

    def test_xyz_ok_marks_a_fixed_fact(self):
        source = (
            "DATUM = (120.0, 0.0, 45.0)  # xyz-ok: PC-O-320 Fig. 2 thrust line\n"
            "PATH = [\n"
            "    (1.0, 2.0, 3.0),  # xyz-ok: manual\n"
            "    (4.0, 5.0, 6.0),\n"
            "]\n"
        )
        self.assertEqual([line for line, _ in C.literal_triples(source)], [4])


    def test_exemption_needs_a_comment_with_a_source(self):
        for tail in ("# xyz-ok", "# xyz-ok:   ", ", '# xyz-ok: manual'"):
            self.assertEqual(len(C.literal_triples("p = (1, 2, 3) " + tail)), 1)


class EvaluateTests(unittest.TestCase):
    def test_allowance_only_decreases(self):
        source = "ALLOWANCE: dict[str, int] = {'a.py': 2}"
        self.assertFalse(C.allowance_increases({"a.py": 1}, source))
        self.assertEqual(len(C.allowance_increases({"a.py": 3, "b.py": 1}, source)), 2)

    def test_pr_allowance_against_base(self):
        source = C.pr_base_file("scripts/coordinate_allowance.py")
        if source is not None:
            self.assertEqual(C.allowance_increases(C.load_allowance(), source), [])

    def test_over_allowance_and_new_files_fail(self):
        failures, notes = C.evaluate({"a.py": 5, "new.py": 1}, {"a.py": 4})
        self.assertEqual(len(failures), 2)
        self.assertIn("allowance 4", failures[0])
        self.assertIn("a new consumer file", failures[1])
        self.assertEqual(notes, [])

    def test_under_allowance_is_a_note_not_a_failure(self):
        failures, notes = C.evaluate({"a.py": 2}, {"a.py": 4, "gone.py": 3})
        self.assertEqual(failures, [])
        self.assertEqual(len(notes), 2)


class ConsumerFileTests(unittest.TestCase):
    def test_consumers_are_powerplants_and_route_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("powerplants/x/install.py", "powerplants/x/research/notes.py", "engines/e/harness_routes.py",
                        "engines/e/crankcase.py", "core/ports.py"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("P = (1.0, 2.0, 3.0)\n")
            found = [p.relative_to(root).as_posix() for p in C.consumer_files(root)]
            self.assertEqual(found, ["engines/e/harness_routes.py", "powerplants/x/install.py"])
            self.assertEqual(C.counts(root), {"engines/e/harness_routes.py": 1, "powerplants/x/install.py": 1})

    def test_repository_is_within_its_allowance(self):
        # This is the check itself: it runs with the unit tests in `ci_checks.py --fast`.
        failures, _notes = C.evaluate(C.counts(), C.load_allowance())
        if failures:
            self.fail("\n".join(failures))


if __name__ == "__main__":
    unittest.main()
