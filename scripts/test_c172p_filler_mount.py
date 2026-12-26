import unittest
from unittest.mock import patch

from scripts import check_c172p_filler_mount as audit

GROUPS = ("seated_mount", "seated_cooler", "withdrawal_mount", "withdrawal_cooler", "mount_cooler")


class FillerMountTest(unittest.TestCase):
    def outcome(self, **hits):
        groups = {group: {"overlaps_mm3": hits.get(group, [])} for group in GROUPS}
        with patch("sys.argv", ["audit"]), patch("builtins.print"), patch.object(audit, "measure", return_value=groups):
            return audit.main()

    def test_a_clear_filler_passes(self):
        self.assertEqual(self.outcome(), 0)

    def test_any_overlap_fails_in_every_group(self):
        for group in GROUPS:
            with self.subTest(group=group):
                self.assertEqual(self.outcome(**{group: [["part", "obstacle", 0.001]]}), 1)
