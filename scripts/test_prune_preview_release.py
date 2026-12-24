import json
import tempfile
import unittest
from pathlib import Path

from scripts.prune_preview_release import main, registry_files, retired

BASE = "https://github.com/o/r/releases/download/preview-latest"


def _registry(*names: str) -> dict:
    return {"models": [{"id": n, "asset": {"file": f"{n}.glb.gz", "url": f"{BASE}/{n}.glb.gz"},
                        "contract": {"url": f"{BASE}/{n}-contract.json"}} for n in names]}


class PrunePreviewReleaseTest(unittest.TestCase):
    def test_registry_files_reads_file_fields_and_release_urls(self):
        self.assertEqual(registry_files(_registry("a-1")), {"a-1.glb.gz", "a-1-contract.json"})

    def test_keeps_what_main_the_open_bake_and_this_upload_name(self):
        assets = ["a-1.glb.gz", "a-1-contract.json", "a-2.glb.gz", "a-3.glb.gz", "b-9.png"]
        out = retired(assets, [_registry("a-1"), _registry("a-2")], keep=["b-9.png"])
        self.assertEqual(out, ["a-3.glb.gz"])

    def test_reads_id_and_name_lines_and_caps_the_count_oldest_first(self):
        assets = ["11\ta-1.glb.gz", "12\ta-0.glb.gz", "13\ta-9.glb.gz", "14\tb-0.png"]
        self.assertEqual(retired(assets, [_registry("a-1")], limit=2), ["12\ta-0.glb.gz", "13\ta-9.glb.gz"])

    def test_ignores_urls_that_are_not_release_downloads(self):
        reg = {"models": [{"source": {"url": "https://example.com/a-4.glb.gz"}}]}
        self.assertEqual(registry_files(reg), set())

    def test_deletes_nothing_without_main_registry_names(self):
        with tempfile.TemporaryDirectory() as d:
            assets, empty = Path(d, "assets.txt"), Path(d, "main.json")
            assets.write_text("a-1.glb.gz\n")
            empty.write_text(json.dumps({"models": []}))
            self.assertEqual(main([str(assets), "--registry", str(empty)]), 1)
            self.assertEqual(main([str(assets), "--registry", str(Path(d, "missing.json"))]), 1)

    def test_the_open_bake_registry_never_stands_in_for_a_missing_main(self):
        with tempfile.TemporaryDirectory() as d:
            assets, earlier = Path(d, "assets.txt"), Path(d, "earlier.json")
            assets.write_text("a-1.glb.gz\na-2.glb.gz\n")
            earlier.write_text(json.dumps(_registry("a-1")))
            self.assertEqual(main([str(assets), "--registry", str(Path(d, "main.json")), "--registry", str(earlier)]), 1)


if __name__ == "__main__":
    unittest.main()
