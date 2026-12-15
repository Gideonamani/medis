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


A, B, X = ("sha256:" + c * 16 for c in "abc")


def record(**changes) -> dict:
    data = {"schema": R.SCHEMA_ID, "name": "p", "title": "P", "version": "1.0.0", "ata": "72-00",
            "effectivity": ["O-320"], "source": "m:f", "interface_hash": X, "interfaces": {"port:pad": A},
            "history": [{"version": "1.0.0", "interface_hash": X, "interfaces": {"port:pad": A}}]}
    data.update(changes)
    return data


def two_step(version: str, interfaces: dict) -> dict:
    return record(version=version, interfaces=interfaces, history=[
        {"version": "1.0.0", "interface_hash": X, "interfaces": {"port:pad": A}},
        {"version": version, "interface_hash": X, "interfaces": interfaces}])


class Rules(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(R.validate(record()), [])
        bad = record(version="1.0", ata="seventy-two", effectivity=[], colour="red", requires={"q": "nope"})
        problems = " ".join(R.validate(bad))
        for word in ("version", "ata", "effectivity", "colour", "requires"):
            self.assertIn(word, problems)

    def test_classify(self):
        self.assertEqual(R.classify({"port:a": A}, {"port:a": A})[0], "none")
        self.assertEqual(R.classify({"port:a": A}, {"port:a": A, "port:b": B}), ("added", ["port:b"], []))
        self.assertEqual(R.classify({"port:a": A}, {"port:a": B})[0], "breaking")
        self.assertEqual(R.classify({"port:a": A, "port:b": B}, {"port:a": A}), ("breaking", [], ["port:b"]))

    def test_a_changed_port_needs_a_major(self):
        self.assertTrue(any("needs at least 2.0.0" in p for p in R.history_problems(two_step("1.1.0", {"port:pad": B}))))
        self.assertEqual(R.history_problems(two_step("2.0.0", {"port:pad": B})), [])

    def test_an_added_port_needs_only_a_minor(self):
        added = {"port:pad": A, "port:new": B}
        self.assertEqual(R.history_problems(two_step("1.1.0", added)), [])
        self.assertTrue(any("needs at least 1.1.0" in p for p in R.history_problems(two_step("1.0.1", added))))
        self.assertTrue(any("use a minor" in p for p in R.history_problems(two_step("2.0.0", added))))

    def test_against_the_base_commit(self):
        old = record()
        sneaky = record(version="1.1.0", interfaces={"port:pad": B})
        honest = record(version="2.0.0", interfaces={"port:pad": B})
        added = record(version="1.1.0", interfaces={"port:pad": A, "port:new": B})
        self.assertTrue(R.compare_with_base(old, sneaky))
        self.assertEqual(R.compare_with_base(old, honest), [])
        self.assertEqual(R.compare_with_base(old, added), [])
        self.assertTrue(R.compare_with_base(old, record(version="1.0.1", interfaces={"port:pad": A, "port:new": B})))
        self.assertEqual(R.compare_with_base(old, record(version="1.0.1")), [])


class Repository(unittest.TestCase):
    def test_records_pass(self):
        problems, _ = C.check(R.discover(REPO), base=None)
        self.assertEqual(problems, [])

    def test_a_moved_pad_fails_until_the_major_is_bumped_then_lists_consumers(self):
        from engines.lycoming_o320_d2j import ports as P

        records = R.discover(REPO)
        housing = next(r for r in records if r.name == "o320-d2j-accessory-housing")
        bumped = f"{int(housing.data['version'].split('.')[0]) + 1}.0.0"
        with P.port_params(magneto_register_offset=(0.0, 3.0)):
            problems, _ = C.check(records, base=None)
            self.assertTrue(any("o320-d2j-accessory-housing changed or removed port:magneto_pad_left" in p
                                and f"Bump to {bumped}" in p for p in problems), problems)
            icd = P.accessory_housing().icd()
            new, new_map = R.interface_hash(icd), R.interface_map(icd)
            housing.data.update(version=bumped, interface_hash=new, interfaces=new_map)
            housing.data["history"] = housing.data["history"] + [
                {"version": bumped, "interface_hash": new, "interfaces": new_map}]
            problems, _ = C.check(records, base=None)
        stale = sorted(p.split(":")[0] for p in problems)
        # Every record that requires the housing's current major (magnetos, harness, sump, cooler hoses) is now stale.
        self.assertEqual(len(stale), len(R.consumers_of(records, "o320-d2j-accessory-housing")), problems)
        self.assertGreaterEqual(len(stale), 2, problems)
        self.assertTrue(all(f"now {bumped}" in p for p in problems), problems)

    def test_malformed_records_are_reported_not_crashed_on(self):
        records = R.discover(REPO)
        housing = next(r for r in records if r.name == "o320-d2j-accessory-housing")
        magnetos = next(r for r in records if r.name == "o320-d2j-magnetos")
        housing.data["version"] = "1.0"
        magnetos.data["requires"] = {"o320-d2j-accessory-housing": "one"}
        problems, _ = C.check(records, base=None)
        text = " ".join(problems)
        self.assertIn("version must be MAJOR.MINOR.PATCH", text)
        self.assertIn("requires must map", text)

    def test_consumed_names_must_exist(self):
        records = R.discover(REPO)
        magnetos = next(r for r in records if r.name == "o320-d2j-magnetos")
        magnetos.data["consumes"] = {"o320-d2j-accessory-housing": ["magneto_pad_center"]}
        problems, _ = C.check(records, base=None)
        self.assertTrue(any("magneto_pad_center" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
