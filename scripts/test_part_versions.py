"""Tests for part records and the semver gate (core/part_record.py, scripts/check_part_versions.py). Plain Python."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from core import part_record as R  # noqa: E402
from scripts import check_part_versions as C  # noqa: E402

ICD = {
    "schema": "medis.icd/v1", "part": {"name": "x", "revision": "A"}, "units": "mm",
    "ports": [{"name": "pad", "kind": "pad", "frame": {"origin": [1.0, 2.0, 3.0], "z_axis": [0.0, 0.0, 1.0],
                                                       "x_axis": [1.0, 0.0, 0.0]}, "source": "drawing"}],
}


class Versions(unittest.TestCase):
    def test_ranges(self):
        cases = [("1.4.2", "^1", True), ("2.0.0", "^1", False), ("1.4.2", "^1.5", False), ("0.3.1", "^0.3", True),
                 ("0.4.0", "^0.3", False), ("1.2.9", "~1.2.3", True), ("1.3.0", "~1.2.3", False),
                 ("1.2.3", "1.2.3", True), ("1.9.0", ">=1.0.0 <2", True), ("2.0.0", ">=1.0.0 <2", False),
                 ("2.1.0", "^1 || ^2", True)]
        for version, spec, want in cases:
            self.assertEqual(R.satisfies(version, spec), want, f"{version} {spec}")

    def test_bad_ranges(self):
        self.assertFalse(R.valid_range("^x"))
        self.assertFalse(R.valid_range(""))
        self.assertTrue(R.valid_range("^1 || ~2.1"))


class Hash(unittest.TestCase):
    def test_header_source_and_noise_do_not_count(self):
        other = copy.deepcopy(ICD)
        other["part"] = {"name": "y", "part_number": "123"}
        other["ports"][0]["source"] = "photo"
        other["ports"][0]["frame"]["origin"][0] += 1e-6
        self.assertEqual(R.interface_hash(ICD), R.interface_hash(other))

    def test_a_moved_or_renamed_port_counts(self):
        moved = copy.deepcopy(ICD)
        moved["ports"][0]["frame"]["origin"][2] += 0.5
        renamed = copy.deepcopy(ICD)
        renamed["ports"][0]["name"] = "pad_left"
        self.assertNotEqual(R.interface_hash(ICD), R.interface_hash(moved))
        self.assertNotEqual(R.interface_hash(ICD), R.interface_hash(renamed))


def record(**changes) -> dict:
    h = "sha256:" + "a" * 16
    data = {"schema": R.SCHEMA_ID, "name": "p", "title": "P", "version": "1.0.0", "ata": "72-00",
            "effectivity": ["O-320"], "source": "m:f", "interface_hash": h,
            "history": [{"version": "1.0.0", "interface_hash": h}]}
    data.update(changes)
    return data


class Rules(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(R.validate(record()), [])
        bad = record(version="1.0", ata="seventy-two", effectivity=[], colour="red", requires={"q": "nope"})
        problems = " ".join(R.validate(bad))
        for word in ("version", "ata", "effectivity", "colour", "requires"):
            self.assertIn(word, problems)

    def test_history_needs_a_major_for_a_new_hash(self):
        a, b = "sha256:" + "a" * 16, "sha256:" + "b" * 16
        minor = record(version="1.1.0", interface_hash=b, history=[{"version": "1.0.0", "interface_hash": a},
                                                                   {"version": "1.1.0", "interface_hash": b}])
        major = record(version="2.0.1", interface_hash=b, history=[{"version": "1.0.0", "interface_hash": a},
                                                                   {"version": "2.0.0", "interface_hash": b}])
        self.assertTrue(any("without a major bump" in p for p in R.history_problems(minor)))
        self.assertEqual(R.history_problems(major), [])

    def test_against_the_base_commit(self):
        old = record()
        sneaky = record(version="1.1.0", interface_hash="sha256:" + "b" * 16)
        honest = record(version="2.0.0", interface_hash="sha256:" + "b" * 16)
        self.assertTrue(R.compare_with_base(old, sneaky))
        self.assertEqual(R.compare_with_base(old, honest), [])
        self.assertEqual(R.compare_with_base(old, record(version="1.0.1")), [])


class Repository(unittest.TestCase):
    def test_records_pass(self):
        problems, _ = C.check(R.discover(REPO), base=None)
        self.assertEqual(problems, [])

    def test_a_moved_pad_fails_until_the_major_is_bumped_then_lists_consumers(self):
        from engines.lycoming_o320_d2j import ports as P

        records = R.discover(REPO)
        with P.port_params(magneto_register_offset=(0.0, 3.0)):
            problems, _ = C.check(records, base=None)
            self.assertTrue(any("o320-d2j-accessory-housing changed" in p and "2.0.0" in p for p in problems),
                            problems)
            housing = next(r for r in records if r.name == "o320-d2j-accessory-housing")
            new = R.interface_hash(P.accessory_housing().icd())
            housing.data.update(version="2.0.0", interface_hash=new)
            housing.data["history"] = housing.data["history"] + [{"version": "2.0.0", "interface_hash": new}]
            problems, _ = C.check(records, base=None)
        stale = sorted(p.split(":")[0] for p in problems)
        self.assertEqual(len(stale), 3, problems)  # magnetos, harness, blast tubes: each requires ^1
        self.assertTrue(all("now 2.0.0" in p for p in problems), problems)

    def test_consumed_names_must_exist(self):
        records = R.discover(REPO)
        magnetos = next(r for r in records if r.name == "o320-d2j-magnetos")
        magnetos.data["consumes"] = {"o320-d2j-accessory-housing": ["magneto_pad_center"]}
        problems, _ = C.check(records, base=None)
        self.assertTrue(any("magneto_pad_center" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
