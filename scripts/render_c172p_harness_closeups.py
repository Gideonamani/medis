#!/usr/bin/env python3
"""Reopened-GLB close-ups of the C172P ignition harness (#70) against the Part 2 parts it was routed around.

Exports the harness and its neighbours (risers, oil-cooler hoses and clamps, breather tube and clamps,
fresh-air SCAT, rear baffles, crankcase, magnetos, mount) to one GLB. Then it snapshots the reopened GLB
with `cad glb snapshot`: for every lead, a close-up at its nearest approach to the nearest part of each neighbour group
within `--near` mm. Contact sheets are written per lead, plus three bay overviews.

The neighbours are read from the installation parts pickle that `cached_parts` writes
(rows of (label, layer, shape)). The harness and the baffles are rebuilt from source, so the cut
passages and the current routes are what get drawn. Start `cad server start` first.

Usage:
  .venv/bin/python scripts/render_c172p_harness_closeups.py --parts inst.pkl --out DIR [--near 150]
"""

from __future__ import annotations

import argparse
import json
import pickle
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

NEIGHBOURS = {
    "riser": r"Exhaust_Riser_Cyl[1-4]",
    "oil_hoses": r"S2495-8-0(272|306)_Oil_Cooler",
    "oil_clamp": r"MS21919DG12_Oil_Return_Clamp",
    "breather": r"(0500118-167_Crankcase_Breather_Tube|S1495-12_Crankcase_Breather_Hose|MS21919DG12_Breather_Clamp)",
    "fresh_scat": r"S1053K20T18_50_Cabin_Heat_Fresh_Air_SCAT",
}
CONTEXT = r"(Crankcase_(Left|Right)_Half|Cylinder_[1-4]__|Slick_4251_.*(housing|main_frame|cover)|REM38E|Shock_Mount|Mount__|drain_tube)"
REAR_BAFFLES = r"Rear|8406R"
LEAD_COLOR = "#ff6d00"


def _ref_color(label: str) -> str | None:
    if label.startswith(("Harness_lead", "Harness_elbow", "Harness_bnut")):
        return LEAD_COLOR
    return None


def collect(parts_pickle: Path):
    import engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing as acc
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import build_c172p_baffles

    harness = list(acc.build_o320_standalone_harness())
    for p in harness:
        c = _ref_color(p.label)
        if c:
            p.color = bd.Color(c)

    def flat(c):
        kids = list(getattr(c, "children", []) or [])
        return [x for k in kids for x in flat(k)] if kids else [c]

    baffles = [b for b in flat(build_c172p_baffles(include_oil_cooler=True)) if re.search(REAR_BAFFLES, b.label)]
    rows = pickle.load(parts_pickle.open("rb"))
    neighbours: dict[str, list[bd.Shape]] = {k: [] for k in NEIGHBOURS}
    context = []
    for label, _layer, shape in rows:
        short = label.split("__", 1)[-1]
        if short.startswith(("Harness_", "Support_", "MS35489-18")) or "Baffle" in label:
            continue
        s = shape if isinstance(shape, bd.Shape) else bd.Solid(shape)
        s.label = short
        hit = next((k for k, pat in NEIGHBOURS.items() if re.search(pat, short)), None)
        if hit:
            neighbours[hit].append(s)
        elif re.search(CONTEXT, label):
            context.append(s)
    return harness, baffles, neighbours, context


def nearest(a: bd.Shape, b: bd.Shape):
    d, pa, pb = a.distance_to_with_closest_points(b)
    return d, (bd.Vector(pa) + bd.Vector(pb)) * 0.5


def camera(target: bd.Vector, direction: tuple[float, float, float], half: float, dist: float = 900.0) -> str:
    """Camera JSON in the viewer's scene frame, which for a GLB is the world mm (Z up)."""
    pos = target + bd.Vector(*direction).normalized() * dist
    return json.dumps({"position": tuple(pos), "target": tuple(target), "orthographicHalfHeight": half})


def write_crop(parts, centre: bd.Vector, size: float, out: Path, keep=()) -> None:
    """Export the parts cut to a cube of `size` mm around `centre`. The kept labels must survive the cut."""
    box = bd.Pos(centre) * bd.Box(size, size, size)
    bb = box.bounding_box()
    crop = []
    for p in parts:
        pb = p.bounding_box()
        if (pb.max.X < bb.min.X or bb.max.X < pb.min.X or pb.max.Y < bb.min.Y or bb.max.Y < pb.min.Y
                or pb.max.Z < bb.min.Z or bb.max.Z < pb.min.Z):
            continue
        try:
            cut = p.intersect(box)
            solids = list(cut.solids()) if cut else []
        except Exception:  # noqa: BLE001 - a part that will not cut is drawn whole
            solids = []
        if not solids and p.label in keep:
            print(f"  note: {p.label} did not cut cleanly; drawn whole in {out.name}", flush=True)
            solids = [p]
        if solids:
            c = bd.Compound(children=list(solids)) if len(solids) > 1 else solids[0]
            c.label, c.color = p.label, p.color
            crop.append(c)
    got = {c.label for c in crop}
    assert all(k in got for k in keep), (keep, out)
    bd.export_gltf(bd.Compound(children=crop), str(out), binary=True, linear_deflection=0.1, angular_deflection=0.1)


def snap(cad: str, glb: Path, png: Path, cam: str, w: int = 900, h: int = 700) -> None:
    subprocess.run([cad, "glb", "snapshot", str(glb), str(png), "--camera", cam, "--width", str(w), "--height", str(h)],
                   check=True, capture_output=True)


def sheet(title: str, panels: list[tuple[Path, str]], dst: Path, cols: int = 3, w: int = 900, h: int = 700) -> None:
    rows = (len(panels) + cols - 1) // cols
    out = Image.new("RGB", (cols * w, rows * (h + 34) + 44), (255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((12, 12), title, fill=(0, 0, 0))
    for i, (p, cap) in enumerate(panels):
        x, y = (i % cols) * w, 44 + (i // cols) * (h + 34)
        im = Image.open(p).convert("RGB")
        im.thumbnail((w, h))
        out.paste(im, (x, y))
        d.text((x + 8, y + h + 8), cap, fill=(0, 0, 0))
    out.save(dst)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parts", type=Path, required=True, help="installation parts pickle (label, layer, shape)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--crop", type=float, default=130.0, help="edge of the cube cut around each junction, mm")
    ap.add_argument("--near", type=float, default=150.0, help="close-up the nearest part of each group within this distance, mm")
    args = ap.parse_args()
    cad = str(ROOT / ".venv" / "bin" / "cad") if (ROOT / ".venv" / "bin" / "cad").exists() else shutil.which("cad") or "cad"
    args.out.mkdir(parents=True, exist_ok=True)
    shots = args.out / "shots"
    shots.mkdir(exist_ok=True)

    harness, baffles, neighbours, context = collect(args.parts)
    glb = args.out / "c172p_harness_closeup_context.glb"
    every = harness + baffles + [s for v in neighbours.values() for s in v] + context
    bd.export_gltf(bd.Compound(children=every), str(glb), binary=True, linear_deflection=0.2, angular_deflection=0.15)
    print(f"exported {len(every)} parts -> {glb}", flush=True)

    record = {"glb": glb.name, "near_mm": args.near, "crop_mm": args.crop, "leads": {}}
    leads = [p for p in harness if p.label.startswith("Harness_lead")]
    for lead in leads:
        panels, rows = [], []
        for group, shapes in neighbours.items():
            if not shapes:
                continue
            d, mid, s = min(((*nearest(lead, s), s) for s in shapes), key=lambda r: r[0])
            if d > args.near:
                continue
            rows.append({"neighbour": s.label, "group": group, "gap_mm": round(d, 2), "at": [round(c, 1) for c in mid]})
            crop_glb = shots / f"{lead.label}__{s.label}.glb"
            write_crop(every, mid, max(args.crop, 1.2 * d + 40.0), crop_glb, keep=(lead.label, s.label))
            for view, cam in (("from aft", "left"), ("from above", "top"), ("iso", "iso")):
                png = shots / f"{lead.label}__{s.label}__{view.replace(' ', '_')}.png"
                snap(cad, crop_glb, png, cam)
                panels.append((png, f"{s.label}  gap {d:.1f} mm  ({view})"))
        record["leads"][lead.label] = rows
        print(lead.label, [(r["neighbour"], r["gap_mm"]) for r in rows], flush=True)
        if panels:
            sheet(f"{lead.label} (orange): nearest approach to each Part 2 neighbour group; reopened GLB of a "
                  f"box of at least {args.crop:.0f} mm around the junction", panels, args.out / f"sheet_{lead.label}.png")

    centre = bd.Vector(-540, 0, 20)
    ov = []
    for name, dirn in (("overview_aft", (-1, 0, 0.25)), ("overview_rh", (-0.4, -1, 0.3)), ("overview_lh", (-0.4, 1, 0.3)),
                       ("overview_top", (-0.2, 0, 1))):
        png = shots / f"{name}.png"
        snap(cad, glb, png, camera(centre, dirn, 330.0), 1200, 900)
        ov.append((png, name))
    sheet("C172P ignition harness (#70): bay overviews, reopened GLB (leads orange)", ov, args.out / "sheet_overview.png", cols=2,
          w=1200, h=900)
    (args.out / "closeups.json").write_text(json.dumps(record, indent=1))
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
