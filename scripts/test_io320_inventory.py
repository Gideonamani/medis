"""Check the B1A source audit against both engine trees without importing CAD."""
import ast
from pathlib import Path
import unittest

ENGINES = Path(__file__).resolve().parents[1] / "engines"
B1A = ENGINES / "lycoming_io320_b1a"


def inventory():
    rows = {}
    for line in (B1A / "research/standalone_inventory.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("| ") or line.startswith(("| D2J", "| ---")):
            continue
        group, names, decision = (cell.strip() for cell in line.strip("|").split("|"))
        if group in rows or not decision:
            raise ValueError(f"Duplicate or undocumented group: {group}")
        rows[group] = {name.strip() for name in names.split(",")}
    return rows


class InventoryTest(unittest.TestCase):
    def test_all_source_modules_classified(self):
        expected = {
            prefix + path.stem
            for folder, prefix in (("assemblies", "assemblies/"), ("subassemblies", ""))
            for path in (B1A / folder).glob("*.py") if path.stem != "__init__"
        }
        self.assertEqual(set().union(*inventory().values()), expected)

    def test_comparison_tracks_standalone_groups(self):
        source = ENGINES / "lycoming_o320_d2j/assemblies/standalone_engine.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        groups = next(node for node in tree.body
                      if isinstance(node, ast.FunctionDef) and node.name == "standalone_groups")
        keys = {node.elts[0].value for node in ast.walk(groups)
                if isinstance(node, ast.Tuple) and len(node.elts) == 3
                and isinstance(node.elts[0], ast.Constant) and isinstance(node.elts[1], ast.Name)}
        self.assertIn("crankcase", keys)
        rows = inventory()
        self.assertEqual(set(rows), keys | {"alternatives", "installation", "reference"})
        for group in keys:
            self.assertTrue(rows[group] - {""}, group)
