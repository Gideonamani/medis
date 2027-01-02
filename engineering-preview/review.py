"""Trusted review policy. Standard library only. Never import the candidate or its manifest."""
import gzip
import hashlib
import io
import json
import math
import re
import struct
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

TARGETS = {"pa24": "Comanche 250 · O-540-A1D5", "pa24-cowling": "Comanche 250 · Cowling"}
REPO = "Gideonamani/medis"
WORKFLOW = ".github/workflows/engineering-preview.yml"
MIB = 1024 * 1024
PATH = re.compile(r"/review/([1-9][0-9]*)/([0-9a-f]{40})/(pa24|pa24-cowling)/(static|motion)/([1-9][0-9]*)/([1-9][0-9]*)/")


@dataclass(frozen=True)
class Review:
    pr: int
    sha: str
    target: str
    mode: str
    run: int
    attempt: int

    @property
    def path(self):
        return f"/review/{self.pr}/{self.sha}/{self.target}/{self.mode}/{self.run}/{self.attempt}/"

    @property
    def artifact(self):
        return self.path.strip("/").replace("/", "-")

    @classmethod
    def parse(cls, path):
        match = PATH.fullmatch(path)
        if not match:
            raise ValueError("Invalid preview address")
        pr, sha, target, mode, run, attempt = match.groups()
        if mode == "motion" and target != "pa24":
            raise ValueError("Cowling review is static")
        return cls(int(pr), sha, target, mode, int(run), int(attempt))

    def check_pr(self, pr):
        if (pr["number"] != self.pr or pr["state"] != "open" or pr["base"]["ref"] != "main"
                or pr["head"]["sha"] != self.sha or (pr["head"]["repo"] or {}).get("full_name") != REPO):
            raise ValueError("Closed, superseded or unsupported PR")

    def check_run(self, run):
        if (run["id"] != self.run or run["run_attempt"] != self.attempt or run["path"] != WORKFLOW
                or run["event"] not in ("workflow_dispatch", "workflow_run") or run["head_branch"] != "main"
                or run["conclusion"] != "success" or run["head_repository"]["full_name"] != REPO
                or (self.mode == "motion" and run["event"] != "workflow_dispatch")):
            raise ValueError("Unverified, failed or superseded run")

    def select(self, artifacts, now):
        matches = [item for item in artifacts if item["name"] == self.artifact]
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous artifact")
        item = matches[0]
        if (item["expired"] or datetime.fromisoformat(item["expires_at"]) <= now
                or not 0 < item["size_in_bytes"] < 17 * MIB):
            raise ValueError("Expired or oversized artifact")
        return item


def inspect_model(payload, mode):
    """Reopen only the single, self-contained binary the pilot supports."""
    if not 0 < len(payload) <= 16 * MIB:
        raise ValueError("Transfer budget exceeded")
    with gzip.GzipFile(fileobj=io.BytesIO(payload)) as stream:
        data = stream.read(40 * MIB + 1)
    if len(data) < 28:
        raise ValueError("Truncated GLB")
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, kind) != (b"glTF", 2, len(data), b"JSON") or not 28 + length <= size <= 40 * MIB:
        raise ValueError("Invalid or oversized GLB")
    binary, tag = struct.unpack_from("<I4s", data, 20 + length)
    if tag != b"BIN\0" or binary + length + 28 != size:
        raise ValueError("Expected one embedded buffer")
    doc = json.loads(data[20:20+length].decode("utf8"))
    allowed = {"EXT_meshopt_compression", "KHR_mesh_quantization", "KHR_materials_clearcoat"}

    def check(value):
        if isinstance(value, list):
            for member in value:
                check(member)
        if isinstance(value, dict):
            if ({"uri", "images", "textures", "extras", "__proto__", "prototype", "constructor"} & value.keys()
                    or set(value.get("extensions", {})) - allowed):
                raise ValueError("External resources or unsupported metadata")
            for member in value.values():
                check(member)
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("Non-finite value")

    if not isinstance(doc, dict):
        raise ValueError("Invalid GLB document")
    check(doc)
    if doc["asset"]["version"] != "2.0" or doc["buffers"][0]["byteLength"] > binary:
        raise ValueError("Bad buffer")
    if sum(buffer["byteLength"] for buffer in doc["buffers"]) > 128 * MIB:
        raise ValueError("Excessive buffer allocation")
    nodes, meshes, materials = doc["nodes"], doc["meshes"], doc["materials"]
    names = [node["name"] for node in nodes if "mesh" in node]
    if not names or len(set(names)) != len(names) or any(
            not isinstance(name, str) or not name.strip() or len(name) > 256 or any(c in name for c in '<>&"')
            for name in names):
        raise ValueError("Expected unique, named parts")
    triangles = 0
    for node in nodes:
        if "mesh" not in node:
            continue
        if not 0 <= node["mesh"] < len(meshes):
            raise ValueError("Invalid mesh")
        parts = meshes[node["mesh"]]["primitives"]
        if not parts:
            raise ValueError("Empty part")
        for primitive in parts:
            if not 0 <= primitive["material"] < len(materials) or primitive.get("mode", 4) != 4:
                raise ValueError("Invalid material or topology")
            position = doc["accessors"][primitive["attributes"]["POSITION"]]
            indices = doc["accessors"][primitive["indices"]]
            if (position["type"] != "VEC3" or position["count"] < 3 or indices["count"] < 3
                    or indices["count"] % 3 or position["min"] == position["max"]):
                raise ValueError("Empty geometry")
            triangles += indices["count"] // 3

    clips = {}
    for clip in doc.get("animations", []):
        duration = max(doc["accessors"][s["input"]]["max"][0] for s in clip["samplers"])
        if duration <= 0 or not clip["channels"] or clip["name"] in clips:
            raise ValueError("Invalid clip")
        clips[clip["name"]] = duration
    if set(clips) != ({"operating-cycle", "exploded"} if mode == "motion" else set()):
        raise ValueError("Unexpected motion for review mode")
    return dict(asset=dict(file="model.glb.gz", encoding="gzip", transferBytes=len(payload), decodedBytes=size,
                           sha256=hashlib.sha256(payload).hexdigest(), decodedSha256=hashlib.sha256(data).hexdigest()),
                metrics=dict(nodeCount=len(nodes), partsCount=len(names), triangleCount=triangles,
                             meshCount=len(meshes), materialCount=len(materials), textureCount=0), clips=clips)


if __name__ == "__main__":
    import sys
    with Path(sys.argv[1]).open("rb") as payload:
        print(json.dumps(inspect_model(payload.read(16 * MIB + 1), sys.argv[2]), indent=2))
