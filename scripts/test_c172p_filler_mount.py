import unittest
from unittest.mock import patch

from scripts import check_c172p_filler_mount as audit


class FillerMountTest(unittest.TestCase):
    def outcome(self, hits, group="seated_mount", regression_only=True):
        argv = ["audit"] + (["--regression-only"] if regression_only else [])
        with patch("sys.argv", argv), patch("builtins.print"), patch.object(
            audit, "measure", return_value={group: {"overlaps_mm3": hits}}
        ):
            return audit.main()

    def test_only_the_existing_pair_can_be_tracked(self):
        hit = [*audit.KNOWN_PAIR, 186.7934]
        self.assertEqual(self.outcome([hit]), 0)
        self.assertEqual(self.outcome([hit], regression_only=False), 1)
        self.assertEqual(self.outcome([], regression_only=False), 0)
        self.assertEqual(self.outcome([[*audit.KNOWN_PAIR, 186.7935]]), 1)
        self.assertEqual(self.outcome([hit, ["seal", "truss", 0.001]]), 1)
        self.assertEqual(self.outcome([hit], "withdrawal_mount"), 1)

    def test_cooler_and_service_contacts_are_never_exempt(self):
        for group in ("seated_cooler", "mount_cooler", "withdrawal_cooler", "withdrawal_mount"):
            with self.subTest(group=group):
                self.assertEqual(self.outcome([["part", "obstacle", 0.001]], group), 1)
