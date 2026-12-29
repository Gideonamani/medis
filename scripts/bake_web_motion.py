#!/usr/bin/env python3
"""Bake named glTF clips into a hash-bound 4212 Lycoming web export."""
import argparse
import gzip
import json
import math
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

if (_ROOT := str(Path(__file__).resolve().parents[1])) not in sys.path:
    sys.path.insert(0, _ROOT)

from core.engine_registry import as_drawn  # noqa: E402
from export_web import MIB, load_budget, optimize  # noqa: E402
from web_glb_writer import GlbBake, digest, multiply, pack_glb, rotate  # noqa: E402

DURATION = 8
SCOPE = ("Illustrative teaching motions. The operating clip shows the exported crank nose "
         "and propeller drive. The separation is an overview. System markers show sequence "
         "and approximate routing, with illustrative speed and spark timing.")


class Bake(GlbBake):
    """An engine's web export: its operating, exploded and system clips."""

    def operating(self, core=None, cylinders=None):
        from web_system_flows import CYLINDERS, operating_stages

        steps = 72
        times = tuple(DURATION * i / steps for i in range(steps + 1))
        spins = [(math.sin(2*math.pi*i/steps), 0, 0, math.cos(2*math.pi*i/steps))
                 for i in range(steps + 1)]
        tracks = []
        for name, index in self.names.items():
            if not (name.startswith(("crankshaft_forging", "prop_bushing_", "72566_"))
                    or "74414_support_Type2_prop_flange" in as_drawn(name)):
                continue
            # CAD +X is forward and becomes GLB +X. Positive +X rotation is clockwise viewed from aft.
            rest = self.transform(index, "rotation", (0, 0, 0, 1))
            tracks.append((index, "rotation", times, [multiply(spin, rest) for spin in spins], "LINEAR"))
            position = self.transform(index, "translation", (0, 0, 0))
            if position[1] or position[2]:
                tracks.append((index, "translation", times, [rotate(spin, position) for spin in spins], "LINEAR"))
        if len(tracks) < 9:
            raise ValueError("Incomplete propeller drive binding")
        stages = operating_stages(cylinders or CYLINDERS)
        if core is None:
            self.operating_tracks = list(tracks)
            self.clip("operating-cycle", "Crank and propeller drive", tracks, True, degrees=720, stages=stages)
            return
        self.operating_tracks = tracks + core.tracks
        shells = [name for name in self.names if name.startswith("Crankcase_") or (
            name.startswith("Cylinder ") and ("nitrided_barrel" in name or "cast_head_" in name))]
        self.clip("operating-cycle", "Four-stroke engine operation", self.operating_tracks, degrees=720,
                  stages=stages,
                  display={"visiblePartIds": core.visible, "ghostPartIds": shells, "allowAssembled": True})
        self.motions[-1]["loopable"] = False

    def explode(self):
        """The shared exploded layout (docs/exploded-view-standard.md, section 0). These exports may carry an exhaust
        and an airbox, so they take the installation's template."""
        from core import explode_layout as L
        from core.legacy_part_roles import role_of
        from core.system_membership import normalize_solver_layers
        from installation_clip import contract_motions, exploded_channels

        boxes = {name: self.box_mm(name) for name in self.names}
        template = L.load_template(installation="tractor_installation")
        layout = L.solve({name: (role_of(name, L.centre(box)), box) for name, box in boxes.items()}, template)
        if found := L.problems(layout):
            raise ValueError("; ".join(found))
        plan = L.clip_plan(layout, template)
        self.teardown_layers = normalize_solver_layers(plan.layer)
        nodes = []
        for name, index in self.names.items():
            x, y, z = self.transform(index, "translation", (0, 0, 0))
            nodes.append((index, name, (x, -z, y)))
        channels = exploded_channels(plan, nodes, lambda p: (p[0], p[2], -p[1]))
        tracks = [(index, path, times, tuple(zip(*[iter(values)] * 3)), "LINEAR") for index, path, times, values in channels]
        self.clip("exploded", "Exploded overview", tracks)
        self.motions[-1:] = contract_motions(plan)

    def systems(self, injected, centerlines_mm=None, cylinders=None):
        from web_system_flows import SystemFlowBuilder

        builder = SystemFlowBuilder(self, centerlines_mm=centerlines_mm, cylinders=cylinders)
        builder.build_all(injected=injected, operating_tracks=getattr(self, "operating_tracks", None))
        self.system_specs = builder.systems


def apply_io320_plumbing(bake, catalogue):
    """Append missing IO-320 intake/exhaust/fuel/oil hardware and replace floating ignition leads."""
    from engines.lycoming_io320_b1a.assemblies.io320_system_plumbing import build_io320_system_plumbing

    plumbing_parts, centerlines_mm = build_io320_system_plumbing()
    group_ids = {g["id"] for g in catalogue["groups"]}
    if "exhaust" not in group_ids:
        catalogue["groups"].append({"id": "exhaust", "label": "Exhaust manifold and stacks"})
    replaced = 0
    added = 0
    for item in plumbing_parts:
        mesh_index = bake.add_cad_mesh([item.shape], color=item.color)
        existed = item.name in bake.names
        bake.add_or_replace_part(item.name, item.label, item.group, mesh_index)
        if existed:
            replaced += 1
        else:
            added += 1
    print(f"IO-320 system plumbing: +{added} added, {replaced} replaced, {len(centerlines_mm)} CAD centerlines")
    return centerlines_mm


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
    parser.add_argument("--plumbing", action="store_true",
                        help="Append IO-320 intake airbox, exhaust stacks, fuel/oil lines and clamped ignition harness")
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
    centerlines_mm = None
    scope = SCOPE
    if args.internals or args.plumbing:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    if args.plumbing or (args.internals and model == "lycoming-io320-b1a"):
        if model == "lycoming-io320-b1a":
            centerlines_mm = apply_io320_plumbing(bake, catalogue)
    if args.internals:
        from web_operating_core import OperatingCore

        core = OperatingCore(bake).build()
        catalogue["groups"].append({"id": "timing-train", "label": "Timing gears and camshaft"})
        scope = ("Teaching reconstruction. The operating view exposes the cranktrain and valve gear, "
                 "complete intake/exhaust/fuel/oil plumbing and clamped ignition harness. "
                 "Valve timing, system paths, partial electrical scope and separation are illustrative.")
        if model == "lycoming-o320-d2j":
            scope += " The D2J uses the shared 320-family internal CAD as an illustrative reconstruction."
    bake.operating(core)
    bake.explode()
    bake.systems(injected=model == "lycoming-io320-b1a", centerlines_mm=centerlines_mm)
    contract = {"schema": "4212.animated-study/v1", "model": model, "scope": scope,
                "reference": catalogue["source"], "groups": catalogue["groups"],
                "parts": bake.parts, "motions": bake.motions,
                "systems": getattr(bake, "system_specs", [])}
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
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from core.system_membership import enrich_contract

    write_export(model, binary, enrich_contract(contract, teardown_layers=bake.teardown_layers), args.out)


if __name__ == "__main__":
    main()
