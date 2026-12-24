"""Audit, export, and clearance-check Cessna 172P (17274010) firewall, mount truss, isolators & battery bay.

Runs the MEDIS geometric validation ladder for Issue #53:
  1. Native solid validity (`is_valid`, positive volume, non-degenerate bbox, BRepCheck_Analyzer)
     and unique labels for firewall bulkhead + nose-gear trunnion, Type 1 (30 deg) mount truss +
     Lord J-9613-49 isolators, and 24 V port firewall battery bay + contactors + cables.
  2. Dimensional & spec assertions against `spec.py`, `c172p_housing_datums.py`, and
     `engines.lycoming_o320_d2j.interfaces.DYNAFOCAL_EARS`.
  3. Teardown layer & exploded-role checks for `c172p_installation.py` and
     its builder (`core.part_roles.with_role`).
  4. STEP round-trip BRepCheck_Analyzer + GLB export mesh & size budget verification.
  5. Exact 3D pairwise interference checks (internal, cross-module, and against C172P baffles,
     8406R oil cooler, closed cowling without placeholder firewall, exhaust/muffler, O-320-D2J
     accessory housing, dual Slick 4371 magnetos, oil filter/breather, MZ-6222 starter,
     ALX-8403 alternator, LW-10828 sump, MA-4SPA carburetor, and optional crankcase).
"""

from __future__ import annotations

import argparse
from itertools import combinations, product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402

from engines.lycoming_o320_d2j import interfaces as D2J_I  # noqa: E402
from engines.lycoming_o320_d2j.subassemblies import (  # noqa: E402
    accessories_and_plumbing as acc,
    accessory_housing as ah,
    carburetor_ma4spa as carb,
    oil_sump_lw10828 as sump,
)
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_installation as INST  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import build_c172p_baffles  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_battery_bay import build_c172p_battery_bay  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_mount import build_c172p_engine_mount  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import (  # noqa: E402
    FIREWALL_FWD_X,
    build_c172p_firewall,
)
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (  # noqa: E402
    C172P_BATTERY_BAY,
    C172P_ENGINE_MOUNT,
    C172P_FIREWALL,
)
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import build_c172p_exhaust  # noqa: E402
from core.part_roles import stated_role  # noqa: E402
from scripts.cad_component_exports import export_component, interferences, validate_parts  # noqa: E402

STEM = "c172p_17274010"


def _flatten_labeled(obj, fallback: str = "") -> list[bd.Solid]:
    """Return labeled Solid instances preserving compound child labels."""
    if isinstance(obj, bd.Solid):
        if not obj.label and fallback:
            obj.label = fallback
        return [obj]
    if isinstance(obj, (list, tuple)):
        out: list[bd.Solid] = []
        for item in obj:
            out.extend(_flatten_labeled(item, fallback))
        return out
    if hasattr(obj, "children") and obj.children:
        out = []
        for child in obj.children:
            lbl = child.label or obj.label or fallback
            if isinstance(child, bd.Solid):
                if not child.label:
                    child.label = lbl
                out.append(child)
            else:
                out.extend(_flatten_labeled(child, lbl))
        return out
    out = []
    for s in obj.solids():
        s.label = obj.label or fallback
        out.append(s)
    return out


def _assert_specs_and_datums(fw: bd.Compound, mnt: bd.Compound, bat: bd.Compound) -> dict:
    """Verify key geometric datums against spec.py, POH arms, and O-320-D2J ear axes."""
    fw_map = {c.label: c for c in fw.children}
    mnt_map = {c.label: c for c in mnt.children}
    bat_map = {c.label: c for c in bat.children}

    # 1. Firewall sheet sits immediately aft of cowling aft edge (-790.0 mm)
    fw_sheet = fw_map["0553006-207_Firewall_Bulkhead_Sheet"]
    fw_bb = fw_sheet.bounding_box()
    assert abs(fw_bb.max.X - FIREWALL_FWD_X) < 0.05, fw_bb.max.X
    assert fw_bb.max.X < H.FIREWALL_X, "Firewall forward face must sit clear of cowling aft edge (-790.0 mm)"
    assert "0543013-1_Nose_Gear_Upper_Fitting" in fw_map
    assert "0543016-1_Nose_Gear_Lower_Fitting" in fw_map
    assert "0543016_Nose_Gear_Strut_Clamp_Cap" in fw_map

    # 2. All 4 mount cups lie on O-320-D2J Type 1 (30 deg) DYNAFOCAL_EARS axes
    cup_s = C172P_ENGINE_MOUNT["cup_center_s_aft"].value
    cup_deltas = {}
    for ear in D2J_I.DYNAFOCAL_EARS:
        tag = ear.name
        bolt = mnt_map[f"AN7-45A_Engine_Mount_Bolt_{tag}"]
        expected = ear.point_along(cup_s)
        # Bolt center should lie cleanly along the ear axis
        bc = bolt.bounding_box().center()
        axis = bd.Vector(*ear.axis).normalized()
        to_bc = bc - bd.Vector(*expected)
        radial_err = (to_bc - axis * to_bc.dot(axis)).length
        assert radial_err < 1.5, f"{tag} bolt axis err {radial_err:.3f} mm"
        cup_deltas[tag] = round(radial_err, 4)

    # Confirm 0551023-1 mount has no nose-gear trunnion labels (firewall-mounted on 17274010)
    assert not any("nose_gear" in k.lower() for k in mnt_map), "Nose-gear trunnion belongs on firewall, not mount"

    # 3. Battery & external-power POH Station 6 arms (-5.0 in & -2.6 in fwd of firewall)
    bat_case = bat_map["C614002-0101_Battery_24V_G242_Case"]
    bat_cx = bat_case.bounding_box().center().X
    expected_bat_x = H.FIREWALL_X + C172P_BATTERY_BAY["battery_poh_arm_fwd_firewall"].value
    assert abs(bat_cx - expected_bat_x) < 1.0, f"Battery X={bat_cx:.2f} vs POH {expected_bat_x:.2f}"

    ext_shroud = bat_map["MS3506-1_Ext_Power_Receptacle_Shroud"]
    ext_cx = ext_shroud.bounding_box().center().X
    expected_ext_x = H.FIREWALL_X + C172P_BATTERY_BAY["ext_power_poh_arm_fwd_firewall"].value
    assert abs(ext_cx - expected_ext_x) < 1.0, f"Ext-power X={ext_cx:.2f} vs POH {expected_ext_x:.2f}"

    # 4. Verify c172p_installation layer_of and the exploded role of every new solid
    for prefix, comp, expected_layers, expected_roles in (
        (INST.PREFIX_FIREWALL, fw, {"cowling"}, {"firewall"}),
        (INST.PREFIX_MOUNT, mnt, {"accessories", "cowling"}, {"engine_mount", "firewall", "mount_bolts", "crankcase_half"}),
        (INST.PREFIX_BATTERY, bat, {"baffles", "intake_exhaust"}, {"battery"}),
    ):
        for child in comp.children:
            full_name = f"{prefix}{child.label}"
            layer = INST.layer_of(full_name)
            assert layer in expected_layers, f"{full_name} mapped to unexpected layer {layer}"
            stated = stated_role(child)
            assert stated is not None, f"{full_name} states no role"
            role = stated.role
            assert role in expected_roles, f"{full_name} leaves with {role}, not with {sorted(expected_roles)}"
            # each canted bolt comes out with its sleeve and aft snubber washer; only the forward isolator half stays on the engine
            bolt_set = prefix == INST.PREFIX_MOUNT and any(
                k in child.label for k in ("Engine_Mount_Bolt", "Spacer_Sleeve", "Snubber_Washer_Aft"))
            assert (role == "mount_bolts") == bolt_set, f"{full_name} leaves with {role}"
            assert role != "crankcase_half" or "Aft" not in child.label, f"{full_name} stays on the engine"

    return {
        "firewall_fwd_x_mm": round(fw_bb.max.X, 3),
        "dynafocal_bolt_axis_radial_err_mm": cup_deltas,
        "battery_center_x_mm": round(bat_cx, 2),
        "poh_expected_battery_x_mm": round(expected_bat_x, 2),
        "ext_power_center_x_mm": round(ext_cx, 2),
        "poh_expected_ext_power_x_mm": round(expected_ext_x, 2),
        "firewall_sheet_span_yz_mm": [
            round(fw_bb.max.Y - fw_bb.min.Y, 1),
            round(fw_bb.max.Z - fw_bb.min.Z, 1),
        ],
        "firewall_pan_depth_mm": C172P_FIREWALL["lower_tunnel_depth"].value,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("/tmp/c172p_issue53_qa"), help="Output directory")
    parser.add_argument("--no-export", action="store_true", help="Skip STEP/GLB exports")
    parser.add_argument("--with-crankcase", action="store_true", help="Include slow full O-320-D2J crankcase check")
    args = parser.parse_args()

    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Building Issue #53 subassemblies...")
    fw = build_c172p_firewall()
    mnt = build_c172p_engine_mount()
    bat = build_c172p_battery_bay()

    fw_labels = validate_parts(fw.children)
    mnt_labels = validate_parts(mnt.children)
    bat_labels = validate_parts(bat.children)
    print(f"Validated solids: firewall={len(fw_labels)}, mount={len(mnt_labels)}, battery_bay={len(bat_labels)}")

    datum_report = _assert_specs_and_datums(fw, mnt, bat)
    print("Datum, spec & story-layer checks PASSED:", json.dumps(datum_report))

    fw_parts = list(fw.children)
    mnt_parts = list(mnt.children)
    bat_parts = list(bat.children)
    assert fw_parts and mnt_parts and bat_parts

    export_report: dict = {}
    if not args.no_export:
        for name, comp in (
            ("firewall_bulkhead", fw),
            ("engine_mount_type1_isolators", mnt),
            ("battery_bay_24v", bat),
        ):
            export_component(comp, out_dir, STEM, name)
            step_path = out_dir / f"{STEM}_{name}.step"
            glb_path = out_dir / f"{STEM}_{name}.glb"
            export_report[name] = {
                "solids": len(comp.children),
                "step_bytes": step_path.stat().st_size,
                "glb_bytes": glb_path.stat().st_size,
            }
            print(
                f"Exported {name}: STEP {step_path.stat().st_size / 1e6:.2f} MB, "
                f"GLB {glb_path.stat().st_size / 1e6:.2f} MB (STEP round-trip & glTF node audit OK)"
            )

        # Combined Part 1 aft-bay deliverable (firewall + mount + battery bay)
        # Note: bd.Compound reparents passed children, so fw_parts/mnt_parts/bat_parts were captured above.
        combined = bd.Compound(
            label="Cessna_172P_17274010_Firewall_Mount_Battery",
            children=[*fw_parts, *mnt_parts, *bat_parts],
        )
        export_component(combined, out_dir, STEM, "firewall_mount_battery")
        comb_glb = out_dir / f"{STEM}_firewall_mount_battery.glb"
        comb_step = out_dir / f"{STEM}_firewall_mount_battery.step"
        export_report["firewall_mount_battery"] = {
            "solids": len(combined.children),
            "step_bytes": comb_step.stat().st_size,
            "glb_bytes": comb_glb.stat().st_size,
        }
        print(
            f"Exported combined firewall_mount_battery: STEP {comb_step.stat().st_size / 1e6:.2f} MB, "
            f"GLB {comb_glb.stat().st_size / 1e6:.2f} MB"
        )
        # Verify web-export optimization keeps Part 1 well inside the 16 MiB transfer / 40 MiB decoded budget
        web_glb = out_dir / f"{STEM}_firewall_mount_battery.web.glb"
        opt_script = ROOT / "tools" / "web-export" / "optimize_model.mjs"
        if opt_script.exists():
            import subprocess

            subprocess.run(["node", str(opt_script), str(comb_glb), str(web_glb)], check=True)
            export_report["firewall_mount_battery"]["web_glb_bytes"] = web_glb.stat().st_size
            assert web_glb.stat().st_size < 6 * 1024 * 1024, (
                f"Web-optimized Part 1 GLB too large: {web_glb.stat().st_size}"
            )
            print(f"Optimized combined web GLB: {web_glb.stat().st_size / 1e6:.2f} MB (well inside 16 MiB budget)")

    # Pairwise 3D interference audit
    new_all = fw_parts + mnt_parts + bat_parts

    baffles_parts = _flatten_labeled(build_c172p_baffles(include_oil_cooler=True))
    cowl_parts = _flatten_labeled(build_c172p_cowling(door_open_deg=0.0, include_firewall=False))
    # The installation's Part 2 exhaust (P696-12 Fig. 70), not the generic firewall_forward study exhaust,
    # which is not in the C172P installation (#15: the KA12 route clears the real riser 2 by 16 mm).
    exh_parts = _flatten_labeled(build_c172p_exhaust())
    acc_parts = (
        _flatten_labeled(ah.accessory_housing_components())
        + _flatten_labeled(acc.build_dual_slick_4371())
        + _flatten_labeled(acc.build_o320_oil_filter_and_breather())
        + _flatten_labeled(acc.build_o320_starter_motor())
        + _flatten_labeled(acc.build_bracketed_alternator())
        + _flatten_labeled(sump.sump_components())
        + _flatten_labeled(carb.carburetor_components())
    )

    checks: dict[str, dict] = {
        "firewall_self": interferences(combinations(fw_parts, 2)),
        "mount_self": interferences(combinations(mnt_parts, 2)),
        "battery_self": interferences(combinations(bat_parts, 2)),
        "firewall_vs_mount": interferences(product(fw_parts, mnt_parts)),
        "firewall_vs_battery": interferences(product(fw_parts, bat_parts)),
        "mount_vs_battery": interferences(product(mnt_parts, bat_parts)),
        "new_vs_baffles_oil_cooler": interferences(product(new_all, baffles_parts)),
        "new_vs_cowling_closed": interferences(product(new_all, cowl_parts)),
        "new_vs_exhaust": interferences(product(new_all, exh_parts)),
        "new_vs_engine_accessories_sump_carb": interferences(product(new_all, acc_parts)),
        # The KA12 starter cable runs forward under the No. 2 cylinder to the MZ-6222, past the intake pipes, the
        # oil drain-back tubes and the lower harness leads. None of them was in this matrix, so its 511 mm^3 pass
        # through induction pipe 2 went unreported (#15, was lycoming-io320-ttc#77).
        "new_vs_engine_induction_drains": interferences(
            product(new_all, _flatten_labeled(acc.build_intake_runners_and_hardware()) + _flatten_labeled(acc.build_oil_drainback_tubes()))
        ),
        "new_vs_ignition_harness": interferences(product(new_all, _flatten_labeled(acc.build_o320_standalone_harness()))),
    }
    if args.with_crankcase:
        from engines.lycoming_o320_d2j.subassemblies import crankcase as d2j_cc

        cc_parts = _flatten_labeled(d2j_cc.build_crankcase(include_hardware=False))
        checks["new_vs_crankcase"] = interferences(product(new_all, cc_parts))

    total_overlaps = 0
    total_tested = 0
    for key, res in checks.items():
        n_hits = len(res["overlaps_mm3"])
        total_overlaps += n_hits
        total_tested += res["pairs_tested"]
        print(f"  [{key}] tested={res['pairs_tested']}, overlaps={n_hits}")
        for hit in res["overlaps_mm3"]:
            print(f"      OVERLAP {hit[0]} <-> {hit[1]}: {hit[2]} mm^3")
    assert total_tested > 500, f"Unexpectedly few bounding-box pairs tested: {total_tested}"

    qa = {
        "stem": STEM,
        "issue": 53,
        "solids": {
            "firewall": len(fw_labels),
            "mount": len(mnt_labels),
            "battery_bay": len(bat_labels),
            "total": len(fw_labels) + len(mnt_labels) + len(bat_labels),
        },
        "datums": datum_report,
        "exports": export_report,
        "interferences": checks,
        "total_overlaps": total_overlaps,
    }
    qa_path = out_dir / f"{STEM}_firewall_mount_battery_qa.json"
    qa_path.write_text(json.dumps(qa, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote QA report: {qa_path}")

    if total_overlaps > 0:
        print(f"FAIL: {total_overlaps} interference(s) detected!", file=sys.stderr)
        return 1
    print("PASS: All solid validity, STEP round-trip, GLB, datum, and 3D clearance checks passed with 0 overlaps.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
