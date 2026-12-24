"""Each engine's small hardware comes from its own parts catalogue, never from another engine's (issue #65)."""

from __future__ import annotations

import ast
import json
import re
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.legacy_part_roles import role_of  # noqa: E402
from families.lycoming_parallel_valve.parts_list import HardwareList, Row  # noqa: E402
from families.lycoming_parallel_valve.variants import VARIANTS, variant  # noqa: E402

D2J = ROOT / "engines" / "lycoming_o320_d2j"
KITS = {(16, 3)}  # listed as a kit; its contents are the rows


def d2j_labels() -> list[str]:
    return [n for n in json.loads((D2J / "fingerprints.json").read_text(encoding="utf-8"))["parts"] if n.startswith("Hw_")]


class HardwareListsTest(unittest.TestCase):
    def test_a_list_belongs_to_its_engine_and_cites_its_own_catalogue(self) -> None:
        for engine_id, v in VARIANTS.items():
            if v.hardware is not None:
                with self.subTest(engine_id):
                    self.assertEqual(v.hardware.engine_id, engine_id)
                    self.assertTrue(v.hardware.catalogue.startswith(v.parts_catalogue))

    def test_no_list_is_taken_from_another_engine(self) -> None:
        for path in (ROOT / "engines").glob("*/hardware_list.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [node.module or ""] if isinstance(node, ast.ImportFrom) else \
                    [a.name for a in node.names] if isinstance(node, ast.Import) else []
                self.assertFalse([n for n in names if n.startswith("engines")], path)

    def test_the_fitter_knows_exactly_the_engines_with_a_list(self) -> None:
        # Read, not imported: the fitter needs the CAD runtime.
        tree = ast.parse((D2J / "subassemblies" / "ipc_hardware.py").read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and any(a.name == "hardware_list" for a in node.names):
                imported.add(node.module.split(".")[1])
        self.assertEqual(imported, {e for e, v in VARIANTS.items() if v.hardware is not None})

    def test_an_unchecked_engine_has_no_list(self) -> None:
        for engine_id in ("lycoming_o320_e2d", "lycoming_o320_d2g", "lycoming_o320_e2h"):
            if not (ROOT / "engines" / engine_id / "hardware_list.py").exists():
                self.assertIsNone(variant(engine_id).hardware)

    def test_the_d2j_rows_are_the_figure_manifests_rows(self) -> None:
        listed = {}
        for path in (D2J / "ipc" / "figures").glob("fig*.json"):
            doc = json.loads(path.read_text(encoding="utf-8"))
            number = re.match(r"fig(\d+)", path.name)
            for item in doc.get("items", []) if number else []:
                if any(n.startswith("Hw_") for n in item["glbNodeIds"]):
                    key = (int(number[1]), int(item["itemNumber"]))
                    if key not in KITS:
                        listed[key] = (item["partNumber"], item["qtyPerAssy"])
        rows = {(r.figure, r.item): (r.part_number, r.qty) for r in variant("lycoming_o320_d2j").hardware.rows}
        self.assertEqual(rows, listed)

    def test_the_d2j_carries_the_quantity_of_every_part_number(self) -> None:
        want: Counter = Counter()
        for r in variant("lycoming_o320_d2j").hardware.rows:
            want[r.part_number] += r.qty - r.unplaced
        self.assertEqual(Counter(n.split("__")[1].split("_")[0] for n in d2j_labels()), want)

    def test_problems_names_a_wrong_count_and_an_unlisted_slot(self) -> None:
        parts = HardwareList("x", "PC-X", (Row("a", 1, 1, "P1", 2), Row("b", 1, 2, "P2", 3, unplaced=1)))
        self.assertEqual(parts.problems(Counter(a=2, b=2)), [])
        self.assertEqual(len(parts.problems(Counter(a=1, b=2, c=1))), 2)
        with self.assertRaises(ValueError):
            HardwareList("x", "PC-X", (Row("a", 1, 1, "P1", 2), Row("a", 1, 2, "P2", 3)))


class HardwareRolesTest(unittest.TestCase):
    """The exploded layout must move each part with what it is fitted to."""

    def test_every_part_has_a_role(self) -> None:
        for name in d2j_labels():
            role_of(name, (0.0, 1.0, 0.0))

    def test_the_bare_engine_can_be_laid_out(self) -> None:
        # An aircraft-only role (baffles, cowling) on an engine part stops the engine's own bake.
        sys.path.insert(0, str(ROOT / "scripts"))
        from installation_clip import plan_for

        parts = json.loads((D2J / "fingerprints.json").read_text(encoding="utf-8"))["parts"]
        plan = plan_for("lycoming-o320-d2j", {name: tuple(p["box"]) for name, p in parts.items()})
        self.assertFalse([n for n in d2j_labels() if n in plan.hidden])

    def test_per_cylinder_parts_leave_with_their_own_cylinder(self) -> None:
        units = defaultdict(set)
        for name in d2j_labels():
            if name.startswith(("Hw_intake_", "Hw_drain_")):
                role = role_of(name, (0.0, 1.0, 0.0))
                units[role.role].add(role.unit)
                if role.role != "sump":
                    self.assertEqual(role.unit, re.search(r"cyl(\d)", name)[1])
        self.assertEqual(units["intake_pipes"], set("1234"))
        self.assertEqual(units["drain_tubes"], set("1234"))


if __name__ == "__main__":
    unittest.main()
