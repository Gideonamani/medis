"""Exercise the bare pair in the CAD test shard while this engine is a draft."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires the CAD toolchain")
class SandcastCaseTest(unittest.TestCase):
    def test_castings_and_machining(self):
        from scripts.check_io520_sandcast_case import check
        check()


class SandcastLayoutTest(unittest.TestCase):
    """Keep the generation and the side-specific interfaces testable without CAD."""

    def test_phase_two_supports(self):
        from families.continental_big_bore import interfaces as i

        webs = i.sandcast_web_centres()
        lands = i.main_lands()
        self.assertEqual(len(lands), 5)
        for (aft, front), (next_aft, next_front) in zip(lands, lands[1:]):
            self.assertLess(next_aft, next_front)
            self.assertLess(next_front, aft)
            self.assertLess(aft, front)
        self.assertLess(lands[1][0], webs[0])
        self.assertGreater(lands[0][1], webs[0])
        for w, (aft, front) in zip(webs[1:], lands[2:], strict=True):
            self.assertLess(aft, w)
            self.assertGreater(front, w)

    def test_case_side_of_cooler(self):
        from families.continental_big_bore import interfaces as i
        from families.continental_big_bore.spec import SANDCAST_CASE, REC

        studs, ports = i.cooler_pattern()
        self.assertEqual(len(studs), 5)
        self.assertEqual(len(ports), 2)
        z = min(v for _, v in studs)
        row = sorted([(x, "stud") for x, v in studs if v == z] + [(x, "oil") for x, v in ports if v == z])
        self.assertEqual([name for _, name in row], ["stud", "oil", "stud", "oil", "stud"])
        self.assertEqual(len({x for x, _ in row}), 5)
        self.assertEqual(SANDCAST_CASE["cooler_stud_span"].status, REC)
