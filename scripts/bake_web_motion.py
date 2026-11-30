#!/usr/bin/env python3
"""Bake named glTF clips into a hash-bound 4212 Lycoming web export."""
import argparse
import gzip
import hashlib
import itertools
import json
import math
import struct
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

from export_web import MIB, load_budget, optimize

DURATION = 8
SCOPE = ("Illustrative teaching motions. The operating clip shows the exported crank nose "
         "and propeller drive. The separation is an overview. System markers show sequence "
         "and approximate routing, with illustrative speed and spark timing.")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pack_glb(doc, binary):
    doc["buffers"][0]["byteLength"] = len(binary)
    encoded = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    return (struct.pack("<4sIIII", b"glTF", 2, 28 + len(encoded) + len(binary), len(encoded), 0x4E4F534A)
            + encoded + struct.pack("<II", len(binary), 0x004E4942) + binary)


def multiply(a, b):
    x, y, z, w = a
    u, v, s, t = b
    return (w*u + x*t + y*s - z*v, w*v - x*s + y*t + z*u,
            w*s + x*v - y*u + z*t, w*t - x*u - y*v - z*s)


def rotate(rotation, point):
    x, y, z, w = rotation
    return multiply(multiply(rotation, (*point, 0)), (-x, -y, -z, w))[:3]


class Bake:
    def __init__(self, source, catalogue):
        _, version, length, size, kind = struct.unpack_from("<4sIIII", source)
        end = 20 + size
        if source[:4] != b"glTF" or version != 2 or length != len(source) or kind != 0x4E4F534A:
            raise ValueError("Expected a complete GLB 2.0")
        binary_size, kind = struct.unpack_from("<II", source, end)
        if kind != 0x004E4942 or end + 8 + binary_size != len(source):
            raise ValueError("Expected one BIN chunk")
        self.doc = json.loads(source[20:end])
        self.binary = bytearray(source[end + 8:])
        self.scene = self.doc["scenes"][self.doc.get("scene", 0)]
        nodes = self.doc["nodes"]
        if (sorted(self.scene["nodes"]) != list(range(len(nodes)))
                or any("mesh" not in n or "matrix" in n or n.get("children") for n in nodes)
                or self.doc.get("animations")):
            raise ValueError("Expected a flat, static teaching export")
        if digest(source) != catalogue["asset_sha256"]:
            raise ValueError("The part catalogue belongs to a different GLB")
        self.names = {node["name"]: i for i, node in enumerate(nodes)}
        if len(self.names) != len(nodes) or set(self.names) != {part["id"] for part in catalogue["parts"]}:
            raise ValueError("Catalogue IDs must match the unique exported node names")
        self.accessors = {}
        self.motions = []
        self.parts = catalogue["parts"]
        for name, index in self.names.items():
            nodes[index].setdefault("extras", {})["cad_part_id"] = name
        self.doc["animations"] = []

    def transform(self, index, field, default):
        return self.doc["nodes"][index].get(field, default)

    def center(self, name):
        node = self.doc["nodes"][self.names[name]]
        positions = [self.doc["accessors"][p["attributes"]["POSITION"]]
                     for p in self.doc["meshes"][node["mesh"]]["primitives"]]
        midpoint = [(min(a["min"][i] for a in positions) + max(a["max"][i] for a in positions)) / 2
                    * node.get("scale", (1, 1, 1))[i] for i in range(3)]
        return tuple(a + b for a, b in zip(rotate(node.get("rotation", (0, 0, 0, 1)), midpoint),
                                          node.get("translation", (0, 0, 0))))

    def accessor(self, values, width):
        values = tuple(values)
        packed = struct.pack(f"<{len(values)}f", *values)
        key = (width, packed)
        if key not in self.accessors:
            views = self.doc["bufferViews"]
            accessors = self.doc["accessors"]
            views.append({"buffer": 0, "byteOffset": len(self.binary), "byteLength": len(packed)})
            floats = struct.unpack(f"<{len(values)}f", packed)
            rows = tuple(floats[i:i + width] for i in range(0, len(floats), width))
            columns = tuple(zip(*rows))
            accessor = {"bufferView": len(views) - 1, "count": len(rows), "componentType": 5126,
                        "type": {1: "SCALAR", 3: "VEC3", 4: "VEC4"}[width],
                        "min": list(map(min, columns)), "max": list(map(max, columns))}
            self.accessors[key] = len(accessors)
            accessors.append(accessor)
            self.binary.extend(packed)
        return self.accessors[key]

    def clip(self, name, label, tracks, loop=False, note="", degrees=None):
        clip = {"name": name, "channels": [], "samplers": []}
        for node, path, times, values, interpolation in tracks:
            width = 4 if path == "rotation" else 3
            output = self.accessor(itertools.chain.from_iterable(values), width)
            clip["channels"].append({"sampler": len(clip["samplers"]), "target": {"node": node, "path": path}})
            clip["samplers"].append({"input": self.accessor(times, 1), "output": output,
                                     "interpolation": interpolation})
        self.doc["animations"].append(clip)
        motion = {"id": name, "label": label, "loop": loop,
                  "stages": [{"progress": 0, "label": label, "note": note}]}
        if degrees:
            motion["degrees"] = degrees
        self.motions.append(motion)

    def marker(self, name, color, clip):
        meshes = self.doc["meshes"]
        materials = self.doc.setdefault("materials", [])
        existing = next((i for i, item in enumerate(meshes) if item.get("name") == color), None)
        if existing is None:
            colors = {"oil": [1, .45, .02, 1], "fuel": [.05, 1, .36, 1], "voltage": [.27, .59, 1, 1],
                      "spark": [1, .9, .25, 1]}
            positions = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
            faces = (0, 2, 4, 2, 1, 4, 1, 3, 4, 3, 0, 4, 2, 0, 5, 1, 2, 5, 3, 1, 5, 0, 3, 5)
            position = self.accessor(itertools.chain.from_iterable(positions[i] for i in faces), 3)
            materials.append({"pbrMetallicRoughness": {"baseColorFactor": colors[color]},
                              "extensions": {"KHR_materials_unlit": {}}})
            used = self.doc.setdefault("extensionsUsed", [])
            if "KHR_materials_unlit" not in used:
                used.append("KHR_materials_unlit")
            existing = len(meshes)
            meshes.append({"name": color, "primitives": [{"attributes": {"POSITION": position},
                                                           "material": len(materials) - 1}]})
        index = len(self.doc["nodes"])
        self.doc["nodes"].append({"name": name, "mesh": existing, "scale": [0, 0, 0],
                                  "extras": {"motion_helper": clip}})
        self.scene["nodes"].append(index)
        return index

    def operating(self, core=None):
        steps = 72
        times = tuple(DURATION * i / steps for i in range(steps + 1))
        spins = [(math.sin(2*math.pi*i/steps), 0, 0, math.cos(2*math.pi*i/steps))
                 for i in range(steps + 1)]
        tracks = []
        for name, index in self.names.items():
            if not (name.startswith(("crankshaft_forging", "prop_bushing_", "72566_"))
                    or "74414_support_Type2_prop_flange" in name):
                continue
            # CAD +X is forward and becomes GLB +X. Positive +X rotation is clockwise viewed from aft.
            rest = self.transform(index, "rotation", (0, 0, 0, 1))
            tracks.append((index, "rotation", times, [multiply(spin, rest) for spin in spins], "LINEAR"))
            position = self.transform(index, "translation", (0, 0, 0))
            if position[1] or position[2]:
                tracks.append((index, "translation", times, [rotate(spin, position) for spin in spins], "LINEAR"))
        if len(tracks) < 9:
            raise ValueError("Incomplete propeller drive binding")
        if core is None:
            self.clip("operating-cycle", "Crank and propeller drive", tracks, True, degrees=720)
            return
        self.clip("operating-cycle", "Four-stroke engine operation", tracks + core.tracks, degrees=720,
                  note="Follow crankshaft, connecting rods, pistons, timing gears and pushrod valve gear.")
        shells = [name for name in self.names if name.startswith("Crankcase_") or (
            name.startswith("Cylinder ") and ("nitrided_barrel" in name or "cast_head_" in name))]
        self.motions[-1]["display"] = {"visiblePartIds": core.visible, "ghostPartIds": shells, "allowAssembled": True}
        self.motions[-1]["loopable"] = False

    def explode(self):
        directions = {"sump": (0, -.18, 0), "accessory-housing": (-.19, 0, 0),
                      "ignition": (-.16, .13, 0), "fuel-induction": (0, -.25, 0),
                      "crankcase": (0, 0, 0)}
        forward = ("crankshaft_forging", "prop_bushing_", "72566_")
        for reverse in (False, True):
            tracks = []
            for part in self.parts:
                name, group = part["id"], part["group"]
                index = self.names[name]
                center = self.center(name)
                offset = directions.get(group, (0, .12, 0))
                if group.startswith("cylinder-") or name.startswith("Crankcase_"):
                    distance = .23 if group.startswith("cylinder-") else .09
                    offset = (0, 0, math.copysign(distance, center[2]))
                if name.startswith(forward) or name == "crank-timing-drive" or "74414_support_Type2_prop_flange" in name:
                    offset = (.20, 0, 0)
                if any(offset):
                    start = self.transform(index, "translation", (0, 0, 0))
                    finish = [a + b for a, b in zip(start, offset)]
                    values = (finish, start) if reverse else (start, finish)
                    tracks.append((index, "translation", (0, 4), values, "LINEAR"))
            self.clip("reassembly" if reverse else "exploded",
                      "Reassembly overview" if reverse else "Exploded overview", tracks)

    def pulse(self, tracks, name, color, points, start, end, size, flash=0):
        clip = {"oil": "oil-flow", "fuel": "fuel-flow", "voltage": "ignition-and-spark",
                "spark": "ignition-and-spark"}[color]
        marker = self.marker(name, color, clip)
        travel = [0]
        for a, b in itertools.pairwise(points):
            travel.append(travel[-1] + math.dist(a, b))
        if travel[-1]:
            times = [start + (end - start)*distance/travel[-1] for distance in travel]
            tracks.append((marker, "translation", times, points, "LINEAR"))
        else:
            self.doc["nodes"][marker]["translation"] = points[0]
        events = [(0, 0), (start, size), (end + flash, 0), (DURATION, 0)]
        events = sorted(dict(events).items())
        tracks.append((marker, "scale", [t for t, _ in events],
                       [(scale,)*3 for _, scale in events], "STEP"))

    def systems(self, injected):
        sump = self.center("74513_Oil_sump_casting" if injected else "LW-10828_sump_study")
        pump = self.center("78528_Oil_pump_body")
        filter_ = self.center("engine_oil_filter_77852_style_cast_adapter")
        tracks = []
        self.pulse(tracks, "Oil circulation", "oil", [sump, pump, filter_, (-.32, .025, 0), sump], .25, 7.9, .013)
        self.clip("oil-flow", "Oil circulation", tracks, True,
                  "Sump, pump, filter and gallery/return schematic. Filter bypass and individual passages are omitted.")

        tracks = []
        if injected:
            inlet = self.center("servo_2524145_12_unmetered_fuel_inlet")
            outlet = self.center("servo_2524145_12_metered_fuel_outlet")
            divider = self.center("divider_2524232_2_schematic_metered_inlet")
            pump = self.center("fuel_pump_HiP_reference_ribbed_fuel_chamber_with_port_bosses_1")
            self.pulse(tracks, "Fuel supply", "fuel", [pump, inlet, outlet, divider], .15, 3, .013)
        else:
            bowl = self.center("10-5217_float_chamber")
            throat = self.center("10-5217_updraft_air_body")
            self.pulse(tracks, "Fuel from float bowl", "fuel", [bowl, throat, sump], .15, 3, .013)
        for number in range(1, 5):
            runner = self.center(f"Induction_runner_cyl_{number}" if injected else f"D2J_induction_pipe_cyl_{number}")
            barrel = self.center(next(name for name in self.names if name.startswith(f"Cylinder {number} · ")))
            if injected:
                points = [self.center(f"divider_2524232_2_divider_outlet_{number}"), barrel]
            else:
                points = [sump, runner, barrel]
            self.pulse(tracks, f"Fuel cylinder {number}", "fuel", points, 3, 7.8, .011)
        note = ("Pump, injection servo, flow divider and cylinder branches." if injected else
                "Float bowl and carburetor throat, then fuel-air mixture through the sump induction runners.")
        self.clip("fuel-flow", "Fuel and induction", tracks, True, note)

        tracks = []
        for firing_index, number in enumerate((1, 3, 2, 4)):
            # Shift the display phase so the first pulse can be shown before the first flash.
            event = .6 + 2*firing_index
            for upper in (True, False):
                level = "upper" if upper else "lower"
                plug = self.center(f"REM38E_cyl_{number}_{level}_terminal")
                spark = self.center(f"Cylinder {number} · spark_plug_insert_{1 if upper else -1}_66796")
                if injected:
                    magneto = f"magneto_{1 if upper else 2}_4373_distributor_housing"
                    lead = f"Ignition_lead_cyl_{number}_{level}"
                else:
                    magneto = f"Slick_{4251 if upper else 4250}_cover"
                    lead = f"Harness_lead_cyl_{number}_{level}"
                path = [self.center(magneto), self.center(lead), plug]
                self.pulse(tracks, f"Voltage {number} {level}", "voltage", path, event-.45, event, .012)
                self.pulse(tracks, f"Spark {number} {level}", "spark", [spark], event, event, .016, .14)
        self.clip("ignition-and-spark", "Ignition voltage and spark", tracks, True,
                  "Dual ignition follows firing order 1–3–2–4. Pulse duration and advance are illustrative.")


def write_export(model, binary, contract, out):
    contract["asset_sha256"] = digest(binary)
    transfer = gzip.compress(binary, compresslevel=9, mtime=0)
    budget = load_budget()
    if len(binary) > budget["decoded_mib_max"] * MIB or len(transfer) > budget["transfer_mib_max"] * MIB:
        raise ValueError("Animated GLB exceeds the repository web size budget")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{model}.glb").write_bytes(binary)
    (out / f"{model}.glb.gz").write_bytes(transfer)
    (out / f"{model}-motion.json").write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf-8")
    print(f"{model}: {len(contract['motions'])} clips, {len(binary):,} GLB bytes, {len(transfer):,} gzip bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--internals", action="store_true", help="Add operating internals from the source CAD")
    parser.add_argument("--optimize", action="store_true", help="Pack geometry and motion with the vendored web optimizer")
    args = parser.parse_args()
    source = args.source.read_bytes()
    if source.startswith(b"\x1f\x8b"):
        source = gzip.decompress(source)
    catalogue = json.loads(args.catalogue.read_text(encoding="utf-8"))
    model = catalogue["model"]
    if model not in ("lycoming-io320-b1a", "lycoming-o320-d2j"):
        parser.error("Expected a 4212 Lycoming part catalogue")
    bake = Bake(source, catalogue)
    core = None
    scope = SCOPE
    if args.internals:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from web_operating_core import OperatingCore

        core = OperatingCore(bake).build()
        catalogue["groups"].append({"id": "timing-train", "label": "Timing gears and camshaft"})
        scope = ("Teaching reconstruction. The operating view exposes the cranktrain and valve gear. "
                 "Valve timing, system paths and separation are illustrative.")
        if model == "lycoming-o320-d2j":
            scope += " The D2J uses the shared 320-family internal CAD as an illustrative reconstruction."
    bake.operating(core)
    bake.explode()
    bake.systems(injected=model == "lycoming-io320-b1a")
    contract = {"schema": "4212.animated-study/v1", "model": model, "scope": scope,
                "reference": catalogue["source"], "groups": catalogue["groups"],
                "parts": bake.parts, "motions": bake.motions}
    bake.scene.setdefault("extras", {})["study"] = {key: value for key, value in contract.items() if key != "parts"}
    binary = pack_glb(bake.doc, bake.binary)
    if args.optimize:
        with TemporaryDirectory(prefix="lycoming-motion-") as temp:
            work = Path(temp)
            source_path = work / "animated.glb"
            source_path.write_bytes(binary)
            report = optimize(source_path, work, model)
            if report["budget_violations"]:
                parser.error("Web optimizer checks failed: " + "; ".join(report["budget_violations"]))
            binary = Path(report["glb_path"]).read_bytes()
    write_export(model, binary, contract, args.out)


if __name__ == "__main__":
    main()
