"""Build, reopen and export the new powerplant and service-study solids."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_o320_d2j.engine import d2j_parts
from engines.lycoming_o320_d2j.spec import D2J
from powerplants.firewall_forward import harness_and_clamps, installation, service_envelopes
from powerplants.layouts import C172, PA30
from powerplants.geometry import styled


def export(parts, label, target):
    model = bd.Compound(label=label, children=parts)
    names = {part.label: part.color for part in parts}
    assert len(names) == len(parts), label
    step = target / (label + ".step")
    assert bd.export_step(model, step)
    reopened = bd.import_step(step)
    assert len(reopened.children) == len(parts)
    meshes = []
    for part in reopened.children:
        solids = part.solids()
        assert len(solids) == 1 and part.volume > 0 and part.is_valid, part.label
        assert BRepCheck_Analyzer(part.wrapped).IsValid(), part.label
        solid = solids[0]
        solid.label, solid.color = part.label, names[part.label]
        meshes.append(solid)
    assert bd.export_gltf(bd.Compound(children=meshes), step.with_suffix(".glb"),
                          binary=True, linear_deflection=.34, angular_deflection=.23)
    print(f"{label}: {len(meshes)} valid reopened STEP solids", flush=True)
    return len(meshes)


def service_study(layout, name, target):
    metadata = {}
    shapes = []
    for op in service_envelopes(layout):
        shape = styled(op.shape, op.name, "#7281c8")
        metadata[op.name] = {"omitted": op.omitted, "released_for_access": op.released_for_access}
        shapes.append(shape)
    assert bd.export_gltf(bd.Compound(children=shapes), target / f"{name}_probes.glb",
                          binary=True, linear_deflection=.25, angular_deflection=.18)
    return metadata


def _c172_additions():
    wires, clamps = harness_and_clamps(d2j_harness=True, c172_heat_clearance=True)
    specific = [part for part in wires if part.label == "Harness_lead_cyl_3_lower"]
    assert len(specific) == 1
    return installation(C172) + clamps + specific


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--probes-only", action="store_true")
    parser.add_argument("--only", choices=("pa30", "d2j", "c172p"))
    args = parser.parse_args()
    folder = args.output
    folder.mkdir(parents=True, exist_ok=True)
    assert abs(D2J["bore"].value - S.bore) < .0001
    assert abs(D2J["stroke"].value - S.stroke) < .0001
    jobs = {
        "d2j": ("o320_d2j_new_geometry", lambda: d2j_parts() + harness_and_clamps(d2j_harness=True)[0]),
        "pa30": ("pa30_installation_additions",
                 lambda: installation(PA30) + [part for group in harness_and_clamps() for part in group]),
        "c172p": ("c172p_installation_additions", _c172_additions),
    }
    counts = {}
    for key, (label, build) in jobs.items():
        if not args.probes_only and (args.only is None or args.only == key):
            counts[label] = export(build(), label, folder)
        else:
            counts[label] = len(bd.import_step(folder / (label + ".step")).children)
    metadata = {"new_solids_reopened": counts}
    for name, layout in (("pa30", PA30), ("c172p", C172)):
        metadata[name] = {
            **asdict(layout), "firewall_x_mm": layout.firewall_x,
            "cowling_nose_x_mm": layout.nose_x, "probes": service_study(layout, name, folder),
        }
    (folder / "build_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    main()
