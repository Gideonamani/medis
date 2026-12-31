#!/usr/bin/env python3
"""Multi-angle reopened-GLB review renders for PA-24-250 Comanche Step 2 (Issue #682).

Exports and renders from reopened GLBs (`cad glb snapshot`):
  1. Closed installation (`pa24_closed.glb`): front, starboard, port, top, underside, both front & rear quarters
  2. Both side cowl doors open (`pa24_open_doors.glb`, 78 deg): both front quarters, both sides, top, underside
  3. Centerline longitudinal cutaway (`pa24_cutaway.glb`): airframe & spinner/hub sectioned along y_local = 0
     with section-cut faces marked cutaway red (`#c62828`, AGENTS.md Principle 3)
  4. Key Step 2 close-ups: spinner/nose-bowl gap, port oil filler plate 18872-10, carb scoop & cabin inlets,
     and side latches / top piano hinge.

Optionally writes a plain-solid pickle (`--pickle build/pa24.pkl`) for `check_static_interference.py`,
`check_pa24_sensitivity.py`, and `check_pa24_cowling_clearances.py`.

  .venv/bin/python scripts/render_pa24_review.py --out build/pa24_review [--pickle build/pa24.pkl]
"""

from __future__ import annotations

import argparse
import json
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

CUTAWAY_RED = "#c62828"


def plain_colour(solid):
    """Strip material handles so `bd.export_gltf` keeps each solid's exact RGBA colour."""
    import build123d as bd

    copy = bd.Solid(solid.wrapped)
    copy.label, copy.color = solid.label, solid.color
    return copy


def _section_cut_centerline(solids: list, placement) -> list:
    """Section-cut cowling, spinner/hub, firewall, and mount along airframe y_local = 0; paint cut faces #c62828."""
    import build123d as bd
    from cad.build123d import paint
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H

    loc = H.airframe_placement(placement)
    loc_inv = loc.inverse()
    # Half-space removing the starboard half (y_local < 0) so viewer from -Y looks cleanly inside the port half
    stbd_cut_local = bd.Solid.make_box(2800.0, 1200.0, 2200.0).moved(bd.Location((-400.0, -1200.0, -1100.0)))
    stbd_cut_world = stbd_cut_local.moved(loc)

    y_out_world = bd.Vector(*H.airframe_dir_to_world((0.0, -1.0, 0.0), placement)).normalized()
    out: list = []
    for s in solids:
        lbl = s.label or ""
        # Check bounding box in airframe-local coordinates
        bb_loc = s.moved(loc_inv).bounding_box()
        if lbl.startswith(("Cowling__", "Firewall__", "Mount__", "Propeller__")):
            if bb_loc.max.Y <= 0.5:
                continue  # strictly starboard of centerline: hide in cutaway
            if bb_loc.min.Y >= -0.5:
                out.append(plain_colour(s))
                continue  # strictly port of centerline: keep intact
            try:
                cut_res = s.cut(stbd_cut_world)
                for p_idx, piece in enumerate(cut_res.solids()):
                    if not (piece.is_valid and piece.volume > 1.0):
                        continue
                    piece_copy = bd.Solid(piece.wrapped)
                    piece_copy.label = lbl if p_idx == 0 else f"{lbl}_cut_{p_idx}"
                    piece_copy.color = s.color
                    out.append(piece_copy)
                    # Add a crisp 0.4 mm cutaway-red (#c62828) cap on every exposed section-cut face at y_local = 0
                    for f_idx, f in enumerate(piece_copy.faces()):
                        fc = bd.Vertex(f.center()).moved(loc_inv).center()
                        if abs(fc.Y) < 1.2 and f.area > 1.0:
                            try:
                                cap = bd.extrude(f, 0.45, dir=y_out_world).solid()
                                cap_copy = bd.Solid(cap.wrapped)
                                cap_copy.label = f"CutawayCap__{lbl}_{p_idx}_{f_idx}"
                                cap_copy.color = CUTAWAY_RED
                                out.append(cap_copy)
                            except Exception:
                                pass
            except Exception:
                out.append(plain_colour(s))
        else:
            # Engine solids: hide starboard-bank cylinders & harness strictly at y_local < -150 mm so core/sump/carb shine
            if bb_loc.max.Y < -140.0:
                continue
            out.append(plain_colour(s))
    return out


def step2_closeup_specs() -> list[tuple[str, str, dict]]:
    """Tight-framed close-ups of Step 2 propeller, spinner, oil plate, scoop/inlets, and door hinge/latches."""
    from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

    x_flange = float(A1D5_I.X_PROP_FLANGE_FRONT)
    oil_pt = H.airframe_point_to_world(
        (
            CW["oil_plate_x_center"].value,
            CW["oil_plate_y_center"].value,
            H.cowl_upper_z_at(CW["oil_plate_x_center"].value, CW["oil_plate_y_center"].value, 0.0),
        )
    )
    scoop_pt = H.airframe_point_to_world((CW["scoop_x_mouth"].value - 80.0, 0.0, CW["scoop_center_z"].value - 20.0))
    latch_pt = H.airframe_point_to_world(
        (
            CW["latch_x_2"].value,
            -H.cowl_half_width_at(CW["latch_x_2"].value, H.cowl_door_rail_z(CW["latch_x_2"].value), 0.0, side=-1),
            H.cowl_door_rail_z(CW["latch_x_2"].value) + 80.0,
        )
    )

    return [
        (
            "closeup_spinner_nose_bowl",
            "Spinner 16443-00, V8433N-7 blades & 22039-03 wide nose bowl (front-starboard 3/4)",
            {
                "position": [x_flange + 760.0, -520.0, 120.0],
                "target": [x_flange + 40.0, -15.0, -15.0],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 340.0,
            },
        ),
        (
            "closeup_oil_filler_plate",
            "Port top cowl SK928-11, 18872-10 oil filler plate, wing stud & 189 364 piano hinge",
            {
                "position": [oil_pt[0] + 120.0, oil_pt[1] + 380.0, oil_pt[2] + 420.0],
                "target": [oil_pt[0], oil_pt[1], oil_pt[2] - 20.0],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 260.0,
            },
        ),
        (
            "closeup_scoop_and_inlets",
            "Lower chin 23134-00 carb scoop, paired 21933-00 cabin air inlets & 21112-00 gear door",
            {
                "position": [scoop_pt[0] + 580.0, -340.0, scoop_pt[2] - 260.0],
                "target": [scoop_pt[0] - 120.0, 0.0, scoop_pt[2] - 40.0],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 320.0,
            },
        ),
        (
            "closeup_side_latches_and_hinge",
            "Starboard door SK928-13, descending lower rail, 3x 12723-00 latches & 189 364 hinge",
            {
                "position": [latch_pt[0] + 80.0, latch_pt[1] - 680.0, latch_pt[2] + 40.0],
                "target": [latch_pt[0], latch_pt[1], latch_pt[2]],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 360.0,
            },
        ),
    ]


def export(out: Path, pickle_path: Path | None = None, skip_cutaway: bool = False) -> dict[str, Path]:
    import build123d as bd

    from core.shared_parts import sharing
    from engines.lycoming_o540_a1d5.assemblies.standalone_engine import standalone_groups
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_installation import pa24_installation_parts
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list
    from scripts.part_store import once

    with run_memo(), sharing(once):
        eng: list[bd.Solid] = []
        for gname, fn, args in standalone_groups():
            eng.extend(cached_list(f"o540_a1d5_{gname}", fn, *args))
        items_closed = pa24_installation_parts(include_engine=True, engine_parts=eng)
        items_open = pa24_installation_parts(
            include_engine=True,
            engine_parts=eng,
            left_door_open_deg=78.0,
            right_door_open_deg=78.0,
        )

    if pickle_path is not None:
        pickle_path.parent.mkdir(parents=True, exist_ok=True)
        plain = [(lp.solid.label, bd.Solid(lp.solid.wrapped)) for lp in items_closed]
        with open(pickle_path, "wb") as fh:
            pickle.dump(plain, fh)
        print(f"wrote {pickle_path} ({len(plain)} solids)", flush=True)

    solids_closed = [plain_colour(lp.solid) for lp in items_closed]
    solids_open = [plain_colour(lp.solid) for lp in items_open]

    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_cowl_surface import mesh_skins

    for solids in (solids_closed, solids_open):
        mesh_skins(s for s in solids if s.label.startswith(("Cowling__", "Propeller__")))
    paths: dict[str, Path] = {
        "closed": out / "pa24_closed.glb",
        "open": out / "pa24_open_doors.glb",
    }
    bd.export_gltf(
        bd.Compound(label="PA24_250_Cowling_Closed", children=solids_closed),
        str(paths["closed"]),
        binary=True,
        linear_deflection=0.45,
        angular_deflection=0.25,
    )
    print(f"wrote {paths['closed']}", flush=True)
    bd.export_gltf(
        bd.Compound(label="PA24_250_Cowling_Open_Doors", children=solids_open),
        str(paths["open"]),
        binary=True,
        linear_deflection=0.45,
        angular_deflection=0.25,
    )
    print(f"wrote {paths['open']}", flush=True)

    if not skip_cutaway:
        cut_solids = _section_cut_centerline([lp.solid for lp in items_closed], H.TRIAL_PLACEMENT)
        mesh_skins(s for s in cut_solids if s.label.startswith(("Cowling__", "Propeller__")))
        paths["cutaway"] = out / "pa24_cutaway.glb"
        bd.export_gltf(
            bd.Compound(label="PA24_250_Centerline_Cutaway", children=cut_solids),
            str(paths["cutaway"]),
            binary=True,
            linear_deflection=0.45,
            angular_deflection=0.25,
        )
        print(f"wrote {paths['cutaway']} ({len(cut_solids)} solids)", flush=True)

    (out / "labels.json").write_text(json.dumps([s.label for s in solids_closed], indent=2))
    return paths


def snap(cad: str, glb: Path, png: Path, camera: str, w: int = 1100, h: int = 760) -> None:
    cmd = [
        cad,
        "glb",
        "snapshot",
        str(glb),
        str(png),
        f"--camera={camera}",
        "--width",
        str(w),
        "--height",
        str(h),
        "--display",
        json.dumps({"mode": "shaded"}),
    ]
    subprocess.run(cmd, check=True)


def snap_closeup(cad: str, glb: Path, png: Path, camera: dict, w: int = 1100, h: int = 760) -> None:
    job = {
        "output": {"tightFrame": False},
        "outputs": [{"path": str(png), "width": w, "height": h, "camera": camera}],
        "display": {"mode": "shaded"},
    }
    subprocess.run([cad, "glb", "snapshot", "--job", json.dumps(job), str(glb)], check=True)


def sheet(title: str, panels: list[tuple[Path, str]], dst: Path, cols: int = 2, w: int = 1100, h: int = 760) -> None:
    rows = (len(panels) + cols - 1) // cols
    canvas = Image.new("RGB", (w * cols, (h + 34) * rows + 44), (245, 246, 248))
    d = ImageDraw.Draw(canvas)
    d.text((16, 12), title, fill=(20, 25, 35))
    for k, (p, label) in enumerate(panels):
        im = Image.open(p).convert("RGB")
        im.thumbnail((w, h))
        x, y = (k % cols) * w, 44 + (k // cols) * (h + 34)
        canvas.paste(im, (x + (w - im.width) // 2, y + 30))
        d.text((x + 12, y + 8), label, fill=(20, 25, 35))
    canvas.save(dst)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "pa24_review")
    ap.add_argument("--pickle", type=Path, default=None, help="also write plain-solid pickle for interference & clearances")
    ap.add_argument("--reuse-glbs", action="store_true", help="reuse existing GLBs in --out instead of re-exporting")
    ap.add_argument("--skip-cutaway", action="store_true", help="skip exporting/rendering centerline cutaway")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cad = str(Path(sys.executable).with_name("cad"))

    if args.reuse_glbs:
        paths = {
            "closed": args.out / "pa24_closed.glb",
            "open": args.out / "pa24_open_doors.glb",
        }
        if not args.skip_cutaway and (args.out / "pa24_cutaway.glb").exists():
            paths["cutaway"] = args.out / "pa24_cutaway.glb"
    else:
        paths = export(args.out, pickle_path=args.pickle, skip_cutaway=args.skip_cutaway)

    # 1. Closed cowling views (front, both quarters, both sides, top, underside, rear quarter)
    closed_views = [
        ("closed_front", "right", "Closed — Front elevation (+X)"),
        ("closed_front_stbd_34", "45:16", "Closed — Front-starboard 3/4"),
        ("closed_front_port_34", "135:16", "Closed — Front-port 3/4"),
        ("closed_starboard", "front", "Closed — Starboard profile (-Y)"),
        ("closed_port", "back", "Closed — Port profile (+Y)"),
        ("closed_top", "top", "Closed — Top plan (+Z)"),
        ("closed_underside", "bottom", "Closed — Underside (-Z)"),
        ("closed_rear_stbd_34", "320:18", "Closed — Rear-starboard 3/4"),
    ]
    made_closed = []
    for name, cam, label in closed_views:
        png = args.out / f"{name}.png"
        snap(cad, paths["closed"], png, cam)
        made_closed.append((png, label))
    sheet(
        "PA-24-250 Comanche (24-3307) — Step 2 Closed Cowling, Propeller & Spinner (3.2 deg right thrust)",
        made_closed,
        args.out / "sheet_cowling_closed.png",
        cols=2,
    )

    # 2. Both side cowl doors open (78 deg)
    open_views = [
        ("open_front_stbd_34", "45:18", "Both sides open (78 deg) — Front-starboard 3/4"),
        ("open_front_port_34", "135:18", "Both sides open (78 deg) — Front-port 3/4"),
        ("open_starboard", "front", "Both sides open (78 deg) — Starboard elevation (-Y)"),
        ("open_port", "back", "Both sides open (78 deg) — Port elevation (+Y)"),
        ("open_top", "top", "Both sides open (78 deg) — Top plan (+Z)"),
        ("open_front", "right", "Both sides open (78 deg) — Front elevation (+X)"),
    ]
    made_open = []
    for name, cam, label in open_views:
        png = args.out / f"{name}.png"
        snap(cad, paths["open"], png, cam)
        made_open.append((png, label))
    sheet(
        "PA-24-250 Comanche (24-3307) — Step 2 Both Side Cowl Doors Open (SK928-12/-13)",
        made_open,
        args.out / "sheet_cowling_open.png",
        cols=2,
    )

    # 3. Centerline longitudinal cutaway (y_local = 0, cut faces #c62828)
    if "cutaway" in paths:
        cut_views = [
            ("cutaway_center_side", "front", "Centerline cut (y_local = 0, #c62828) — Starboard elevation"),
            ("cutaway_front_34", "45:14", "Centerline cut — Front-starboard 3/4"),
            ("cutaway_rear_34", "320:14", "Centerline cut — Rear-starboard 3/4"),
            ("cutaway_low_34", "40:-18", "Centerline cut — Low chin/carb-scoop 3/4"),
        ]
        made_cut = []
        for name, cam, label in cut_views:
            png = args.out / f"{name}.png"
            snap(cad, paths["cutaway"], png, cam)
            made_cut.append((png, label))
        sheet(
            "PA-24-250 Comanche (24-3307) — Centerline Longitudinal Section Cut (#c62828)",
            made_cut,
            args.out / "sheet_cutaway.png",
            cols=2,
        )

    # 4. Step 2 Detail close-ups
    close_panels = []
    for name, title, cam in step2_closeup_specs():
        png = args.out / f"{name}.png"
        snap_closeup(cad, paths["closed"], png, cam)
        close_panels.append((png, title))
    sheet(
        "PA-24-250 Comanche (24-3307) — Step 2 Detail Close-ups",
        close_panels,
        args.out / "sheet_step2_closeups.png",
        cols=2,
    )

    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
