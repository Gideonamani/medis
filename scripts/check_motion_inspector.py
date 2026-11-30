#!/usr/bin/env python3
"""Check the completeness gate's eyes: build a tiny GLB with known animation, run the real inspector on it, and compare.

    python scripts/check_motion_inspector.py

Needs Node 22 and ``npm ci --prefix tools/web-export`` (the same tier as the optimizer smoke test). It writes a GLB by hand with
three clips: one slides a node exactly 20 mm and turns another exactly 90 degrees, one is frozen (its keyframes never change), and one
has no channels at all. The inspector must report those numbers, and the completeness policy must judge them as it should. If this
passes, "the file has an exploded clip" is a measurement of the file and not a claim about it.
"""

from __future__ import annotations

import json
import math
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import release_descriptor as rd  # noqa: E402


def write_test_glb(path: Path) -> None:
    half = math.sin(math.radians(45))  # a quaternion for 90 degrees about Z is (0, 0, sin 45, cos 45)
    times = struct.pack("<2f", 0.0, 1.0)
    slide = struct.pack("<6f", 0, 0, 0, 0.02, 0, 0)  # node "Slider": 0 -> 20 mm along x
    turn = struct.pack("<8f", 0, 0, 0, 1, 0, 0, half, half)  # node "Spinner": 0 -> 90 degrees about z
    still = struct.pack("<6f", 0.5, 0.5, 0.5, 0.5, 0.5, 0.5)  # node "Statue": never changes
    blobs = [times, slide, turn, still]
    offsets, cursor = [], 0
    for blob in blobs:
        offsets.append(cursor)
        cursor += len(blob)
    views = [{"buffer": 0, "byteOffset": o, "byteLength": len(b)} for o, b in zip(offsets, blobs)]
    accessors = [
        {"bufferView": 0, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0.0], "max": [1.0]},
        {"bufferView": 1, "componentType": 5126, "count": 2, "type": "VEC3"},
        {"bufferView": 2, "componentType": 5126, "count": 2, "type": "VEC4"},
        {"bufferView": 3, "componentType": 5126, "count": 2, "type": "VEC3"},
    ]
    samplers = [{"input": 0, "output": 1, "interpolation": "LINEAR"}, {"input": 0, "output": 2, "interpolation": "LINEAR"},
                {"input": 0, "output": 3, "interpolation": "LINEAR"}]
    document = {
        "asset": {"version": "2.0", "generator": "scripts/check_motion_inspector.py"},
        "scene": 0, "scenes": [{"nodes": [0, 1, 2]}],
        "nodes": [{"name": "Slider"}, {"name": "Spinner", "extras": {"cad_part_id": "SpinnerPart"}}, {"name": "Statue"}],
        "animations": [
            {"name": "Exploded overview", "samplers": samplers[:2], "channels": [
                {"sampler": 0, "target": {"node": 0, "path": "translation"}}, {"sampler": 1, "target": {"node": 1, "path": "rotation"}}]},
            {"name": "Operating mechanism", "samplers": samplers[2:], "channels": [{"sampler": 0, "target": {"node": 2, "path": "translation"}}]},
            {"name": "Reassembly overview", "samplers": [], "channels": []},
        ],
        "buffers": [{"byteLength": cursor}], "bufferViews": views, "accessors": accessors,
    }
    body = json.dumps(document, separators=(",", ":")).encode("utf-8")
    body += b" " * (-len(body) % 4)
    binary = b"".join(blobs)
    binary += b"\0" * (-len(binary) % 4)
    total = 12 + 8 + len(body) + 8 + len(binary)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(body), b"JSON") + body
                     + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def main() -> int:
    failures: list[str] = []

    def expect(label: str, actual: object, wanted: object, tolerance: float = 0.0) -> None:
        good = abs(actual - wanted) <= tolerance if isinstance(wanted, float) else actual == wanted
        if not good:
            failures.append(f"{label}: got {actual!r}, wanted {wanted!r}")

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "known.glb"
        write_test_glb(path)
        measured = rd.measure_motion(path)

    clips = {clip["name"]: clip for clip in measured["animations"]}
    expect("clip names", sorted(clips), ["Exploded overview", "Operating mechanism", "Reassembly overview"])
    exploded = {part["part"]: part for part in clips["Exploded overview"]["parts"]}
    expect("slider travel (mm)", exploded["Slider"]["translation_mm"], 20.0, 0.01)
    expect("spinner turn (deg)", exploded["SpinnerPart"]["rotation_deg"], 90.0, 0.01)
    expect("a part is named by its cad_part_id when it has one", "SpinnerPart" in exploded, True)
    expect("duration (s)", clips["Exploded overview"]["duration_s"], 1.0, 1e-6)
    still = clips["Operating mechanism"]["parts"][0]
    expect("a frozen track moves nothing (mm)", still["translation_mm"], 0.0, 1e-9)
    expect("a clip with no channels has no parts", clips["Reassembly overview"]["parts"], [])

    judged = rd.assess_motion(measured, rd.load_completeness())["requirements"]
    expect("exploded with two parts moved is judged", judged["exploded"]["status"], "met")
    expect("a frozen operating clip is not 'met'", judged["operating"]["status"], "frozen")
    expect("a channel-less reassembly clip is not 'met'", judged["reassembly"]["status"], "frozen")

    for failure in failures:
        print("FAIL:", failure)
    print("motion inspector: " + ("measured the known file correctly" if not failures else f"{len(failures)} failure(s)"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
