"""Regression checks for the system links in exported study contracts."""
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from scripts import verify_4212_export as export


class FlowSystemTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.asset = Path(tmp.name) / "study.glb"
        self.contract = self.asset.with_suffix(".json")
        chunk = b'{"nodes":[{"name":"motor","mesh":0}]}'
        chunk += b" " * (-len(chunk) % 4)
        raw = struct.pack("<4sIIII", b"glTF", 2, 20 + len(chunk), len(chunk), 0x4E4F534A) + chunk
        self.asset.write_bytes(raw)
        self.motion = {"id": "crank", "systemId": "starting"}
        self.flow = {"id": "starting-system", "motionId": "crank", "systemId": "starting",
                     "componentIds": ["motor"]}
        self.data = {
            "schema": "4212.animated-study/v1", "asset_sha256": hashlib.sha256(raw).hexdigest(),
            "systemTaxonomy": "medis.systems/v1",
            "parts": [{"id": "motor", "primarySystem": "starting", "secondarySystems": [],
                       "role": "component", "teardownLayer": 0}],
            "motions": [self.motion], "systems": [self.flow],
        }

    def errors(self):
        self.contract.write_text(json.dumps(self.data), encoding="utf-8")
        animation = {"name": "crank", "parts": [], "channels": 1, "duration_s": 8}
        with patch.object(export.subprocess, "run") as inspect:
            inspect.return_value.stdout = json.dumps({"animations": [animation]})
            return export.verify(self.asset, self.contract)["errors"]

    def test_matching_and_legacy_flows(self):
        self.assertEqual(self.errors(), [])
        del self.motion["systemId"], self.flow["systemId"]
        self.assertIn("systemId", str(self.errors()))
        del self.data["systemTaxonomy"]
        self.assertEqual(self.errors(), [])

    def test_wrong_motion_system(self):
        self.motion["systemId"] = "electrical"
        self.assertIn("starting-system", str(self.errors()))
        del self.motion["systemId"]
        self.assertIn("systemId", str(self.errors()))

    def test_matching_invalid_ids(self):
        for value in ("legacy", None, [], "installation_structure"):
            with self.subTest(value=value):
                self.motion["systemId"] = self.flow["systemId"] = value
                self.assertIn("systemId", str(self.errors()))
