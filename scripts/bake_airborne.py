"""Airborne 211CC component study. CAD imports stay outside fast discovery."""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from web_glb_writer import GlbBake as Bake, digest, pack_glb
from export_web import optimize
from surface_normals import smooth
from accessories.airborne_211cc.kinematics import vane_radius
from accessories.airborne_211cc.spec import DRIVE_RATIO, VANES


def static_model():
    from accessories.airborne_211cc.geometry import build_study_parts

    doc = {"asset": {"version": "2.0"}, "buffers": [{}], "scenes": [{"nodes": []}],
           "nodes": [], "meshes": [], "bufferViews": [], "accessors": [], "animations": []}
    bake = Bake.for_existing_document(doc, bytearray(), [])
    for name, solid, color in build_study_parts():
        rgb = [(int(color[i:i+2], 16)/255)**2.2 for i in (1, 3, 5)]
        ghost = name.endswith(("_body", "_cover", "_adapter", "_Flange"))
        if ghost:
            rgb = [.22, .42, .56]
        mesh = bake.add_cad_mesh([solid], rgb, tolerance=.08, angular=.15)
        smooth(bake, mesh, [solid])
        if ghost:
            mat = doc["materials"][doc["meshes"][mesh]["primitives"][0]["material"]]
            mat.update(alphaMode="BLEND", doubleSided=True)
            mat["pbrMetallicRoughness"]["baseColorFactor"][3] = .16
        group = "pump" if name.startswith("211CC") else "drive"
        bake.add_or_replace_part(name, name.replace("_", " "), group, mesh, "Reconstructed training model")
    return bake


# Axial travel in mm, measured from each part's assembled pose.
def travel(name):
    if "Vane_" in name or "rotor" in name:
        return 32
    if name == "211CC_Inlet_nipple":
        return 115
    if "Outlet_nipple" in name or "cover" in name:
        return 145
    return {"211CC_Dry_air_pump_body": 115, "211CC_Flange": 0, "211CC_Drive_coupling": 0,
            "8313_Vacuum_pump_gasket": -24, "06A19956_Seal": -45,
            "61098_Vacuum_pump_drive_adapter": -75, "STD-1774_Dowel": -75,
            "72970_Driven_gear": -146, "61183_Accessory_adapter_gasket": -100}[name]


def operating_tracks(bake):
    # Local build Z maps to glTF X. Facing the engine pad from +X, CCW is positive X rotation.
    # One pump revolution in four teaching seconds. The crank is outside this study.
    times = [i/60 for i in range(241)]
    crank_speed = math.tau / (4 * DRIVE_RATIO.value)
    angles = [crank_speed*t*DRIVE_RATIO.value for t in times]
    rotations = [(math.sin(a/2), 0, 0, math.cos(a/2)) for a in angles]
    for name, node in bake.names.items():
        if "_Vane_" in name:
            phase = (int(name.split("_")[-1])-1)*math.tau/int(VANES.value)
            positions = []
            for a in angles:
                theta = phase-a
                dr = (vane_radius(theta)-vane_radius(phase))/1000
                positions.append((0, -math.cos(theta)*dr, math.sin(theta)*dr))
            yield node, "translation", times, positions, "LINEAR"
        elif name not in ("72970_Driven_gear", "211CC_Carbon_rotor", "211CC_Drive_coupling"):
            continue
        yield node, "rotation", times, rotations, "LINEAR"


def bake_study(baker, name, out, engine_cache=None):
    from verify_4212_export import verify

    bake = static_model()
    bake.clip("operating-cycle", "Operating mechanism", list(operating_tracks(bake)), loop=True,
              note="Facing the engine drive pad, the six vanes slide as the rotor turns counterclockwise.")
    tracks = [(node, "translation", [0, 4], [(0, 0, 0), (travel(part)/1000, 0, 0)], "LINEAR")
              for part, node in bake.names.items() if travel(part)]
    bake.clip("exploded", "Exploded overview", tracks, note="Separate along the drive axis.")
    bake.motions.append({"id": "reassembly", "label": "Reassembly overview", "clip": "exploded",
                         "reverse": True, "loop": False,
                         "stages": [{"progress": 0, "label": "Return to the assembled position"}]})
    contract = {"schema": "4212.animated-study/v1", "model": "airborne-211cc",
                "scope": "Reconstructed dry air pump. Illustrative motion, not service data.",
                "groups": [{"id": "pump", "label": "Airborne 211CC"}, {"id": "drive", "label": "61098 drive"}],
                "parts": bake.parts, "motions": bake.motions}
    out.mkdir(parents=True, exist_ok=True)
    source = out / f"{name}.unopt.glb"
    source.write_bytes(pack_glb(bake.doc, bake.binary))
    result = optimize(source, out, name)
    if result["budget_violations"] or not result["roundTripExact"] or not result["trianglesUnchanged"]:
        raise ValueError(result)
    glb, path = out / f"{name}.glb", out / f"{name}-contract.json"
    contract["asset_sha256"] = digest(glb.read_bytes())
    path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    report = verify(glb, path)
    if report["errors"]:
        raise ValueError(report)
    return glb, path
