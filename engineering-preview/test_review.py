"""Lifecycle, trust boundary and GLB policy. No network or CAD required."""
import gzip
import hashlib
import io
import json
import os
import struct
import unittest
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import serve
from request import select
from review import REPO, WORKFLOW, Review, inspect_model

SHA = "b" * 40
R = Review(718, SHA, "pa24", "static", 40, 1)
PR = dict(number=718, state="open", base=dict(ref="main"), labels=[],
          head=dict(sha=SHA, repo=dict(full_name=REPO)))
RUN = dict(id=40, run_attempt=1, path=WORKFLOW, event="workflow_dispatch", head_branch="main",
           head_repository=dict(full_name=REPO), conclusion="success", created_at="2027-01-01T00:00:00Z")
ITEM = dict(id=23, name=R.artifact, size_in_bytes=1024, expired=False, expires_at="2027-01-04T00:00:00Z")
NOW = datetime(2027, 1, 2, tzinfo=timezone.utc)


def sample(**changes):
    doc = dict(asset=dict(version="2.0"), nodes=[dict(name="Cowling__Door", mesh=0)],
               meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1, material=0)])],
               buffers=[dict(byteLength=44)], materials=[{}], scene=0, scenes=[dict(nodes=[0])],
               bufferViews=[dict(buffer=0, byteLength=36), dict(buffer=0, byteOffset=36, byteLength=6)],
               accessors=[dict(type="VEC3", componentType=5126, bufferView=0, count=3, min=[0,0,0], max=[1,1,0]),
                          dict(type="SCALAR", count=3, componentType=5123, bufferView=1)])
    doc.update(changes)
    header = json.dumps(doc).encode()
    header += b" " * (-len(header) % 4)
    binary = struct.pack("<9f3H2x", 0,0,0, 1,0,0, 0,1,0, 0,1,2)
    return gzip.compress(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(binary), len(header), b"JSON")
                         + header + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


class ReviewTests(unittest.TestCase):
    def test_health_needs_build_and_credential_without_github_call(self):
        def probe():
            status = []
            body = serve.application(dict(REQUEST_METHOD="GET", PATH_INFO="/healthz"),
                                     lambda code, headers: status.append(code))
            return status[0], b"".join(body)

        with TemporaryDirectory() as folder, patch.object(serve, "SITE", Path(folder)), \
                patch.dict(os.environ, REVIEW_TOKEN="test-only"), patch.object(serve, "github") as github:
            self.assertEqual(probe()[0], "503 Service Unavailable")
            (serve.SITE / "review.html").touch()
            (serve.SITE / "assets").mkdir()
            (serve.SITE / "assets/review-built.js").touch()
            self.assertEqual(probe(), ("200 OK", b"ready"))
            del os.environ["REVIEW_TOKEN"]
            self.assertEqual(probe()[0], "503 Service Unavailable")
            github.assert_not_called()

    def test_two_pushes_and_close(self):
        R.check_pr(PR)
        for change in [dict(state="closed"), dict(head=dict(PR["head"], sha="a"*40)),
                       dict(head=dict(PR["head"], repo=dict(full_name="outside/medis")))]:
            with self.assertRaises(ValueError):
                R.check_pr(dict(PR, **change))

    def test_concurrent_pr_isolation(self):
        other = Review(719, SHA, "pa24", "static", 41, 1)
        self.assertEqual(Review.parse(R.path), R)
        self.assertNotEqual(other.path, R.path)
        self.assertEqual(R.select([ITEM, dict(ITEM, name=other.artifact)], NOW), ITEM)
        with self.assertRaises(ValueError):
            other.select([ITEM], NOW)

    def test_failed_export_wrong_workflow_and_rerun(self):
        R.check_run(RUN)
        for change in [dict(conclusion="failure"), dict(conclusion=None), dict(run_attempt=2),
                       dict(path="other"), dict(head_branch="candidate"), dict(event="pull_request")]:
            with self.assertRaises(ValueError):
                R.check_run(dict(RUN, **change))

    def test_expiry_and_missing_artifact(self):
        for entries in [[], [ITEM, ITEM], [dict(ITEM, expired=True)], [dict(ITEM, expires_at=NOW.isoformat())]]:
            with self.assertRaises(ValueError):
                R.select(entries, NOW)

    def test_manual_pin_and_motion(self):
        inputs = dict(pr="718", sha=SHA, target="pa24", mode="motion")
        request = lambda: select(dict(inputs=inputs), lambda n: PR, 40, 1)
        self.assertEqual(request().mode, "motion")
        for values in [dict(sha="c"*40), dict(target="pa24-cowling"), dict(mode="untrusted")]:
            with self.assertRaises(ValueError):
                select(dict(inputs=dict(inputs, **values)), lambda n: PR, 40, 1)

    def test_refresh_opt_in(self):
        event = dict(workflow_run=dict(event="pull_request", pull_requests=[dict(number=718)], head_sha=SHA))
        self.assertIsNone(select(event, lambda n: PR, 40, 1))
        enabled = dict(PR, labels=[dict(name="engineering-preview")])
        self.assertEqual(select(event, lambda n: enabled, 40, 1), R)

    def test_only_embedded_static_geometry(self):
        self.assertEqual(inspect_model(sample(), "static")["metrics"]["partsCount"], 1)
        for change in [dict(images=[{}]), dict(buffers=[dict(uri="external")]), dict(nodes=[]),
                       dict(nodes=[dict(name="<script>", mesh=0)]), dict(meshes=[dict(primitives=[])])]:
            with self.assertRaises(ValueError):
                inspect_model(sample(**change), "static")
        with self.assertRaises(ValueError):
            inspect_model(sample(), "motion")

    def test_truncated_artifact(self):
        with self.assertRaises(ValueError):
            inspect_model(gzip.compress(b"glTF"), "static")
        def truncated(*args):
            raise EOFError("truncated gzip")
        result = []
        serve.application(dict(REQUEST_METHOD="GET", PATH_INFO=R.path+"model.glb.gz"),
                          lambda status, headers: result.append(status), resolve=truncated)
        self.assertEqual(result, ["410 Gone"])

    def test_archive_and_digest(self):
        for extra in [False, True]:
            z = io.BytesIO()
            with zipfile.ZipFile(z, "w") as archive:
                archive.writestr("model.glb.gz", sample())
                if extra:
                    archive.writestr("review.html", "untrusted")
            digest = "sha256:" + hashlib.sha256(z.getvalue()).hexdigest()
            with patch.object(serve, "github", return_value="https://example.invalid"), \
                    patch.object(serve.urllib.request, "urlopen", side_effect=lambda *a, **k: io.BytesIO(z.getvalue())):
                with self.assertRaises(ValueError):
                    serve.model(23, "bad digest", "static")
                if extra:
                    with self.assertRaises(ValueError):
                        serve.model(23, digest, "static")
                else:
                    self.assertEqual(serve.model(23, digest, "static")[1]["metrics"]["triangleCount"], 1)

    def test_closed_pr_blocks_even_a_cached_model(self):
        with patch.object(serve, "github", return_value=dict(PR, state="closed")), patch.object(serve, "model") as model:
            result = []
            serve.application(dict(REQUEST_METHOD="GET", PATH_INFO=R.path+"model.glb.gz"),
                              lambda status, headers: result.append(status))
            self.assertEqual(result, ["410 Gone"])
            model.assert_not_called()


if __name__ == "__main__":
    unittest.main()
