"""Exercise the bare pair in the CAD test shard while this engine is a draft."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires the CAD toolchain")
class SandcastCaseTest(unittest.TestCase):
    def test_castings_and_machining(self):
        from scripts.check_io520_sandcast_case import check
        check()
