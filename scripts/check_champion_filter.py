"""Check native CH48000 geometry in the standalone frame and on the study adapter."""
import json
import math

from accessories.champion_oil_filter.spec import APPLICATIONS, VARIANTS, mm


def check_dimensions(number, *, length, diameter, seal_x, stud_length):
    """Measure from the seal, excluding the stud and printed ink from catalogue A and D."""
    variant = VARIANTS[number]
    expected = dict(length=variant.length.value, diameter=mm("diameter"), seal_x=0.,
                    stud_length=mm("stud_length") if variant.thread_class == "2A" else 0.)
    measured = dict(length=length, diameter=diameter, seal_x=seal_x, stud_length=stud_length)
    for key, target in expected.items():
        if not math.isclose(measured[key], target, abs_tol=.001, rel_tol=0):
            raise ValueError(f"{number} {key}: measured {measured[key]}, expected {target} mm")
    return {key: round(value, 4) for key, value in measured.items()}


def check_flow_spaces(parts):
    """Flood the intact element with the paper treated as an impermeable boundary."""
    import build123d as bd
    from accessories.champion_oil_filter.spec import SERIES

    plate = parts["canister_base"].bounding_box()
    top = parts["filter_closed_end_cap"].bounding_box().max.X
    mid = (plate.max.X + top) / 2
    start = plate.max.X - .2  # Inside the plate, beyond the exterior gasket recess.
    # Bound the test inside the can, just outside the folds, through the base holes.
    radius = mm("element_od") / 2 + .5
    chamber = bd.Pos(X=(start + top + 1) / 2) * bd.Rot(Y=90) * bd.Cylinder(
        radius, top + 1 - start)
    stud = parts["canister_base_threaded_stud"]
    keys = ("canister_base", "spin_on_canister_base_seam", "spin_on_canister",
            "filter_inlet_end_cap", "filter_closed_end_cap", "filter_media_study",
            "perforated_center_tube_envelope")
    spaces = chamber.cut(stud, *(parts[k] for k in keys)).solids()
    gap = (mm("tube_od") / 2 + mm("fold_root_radius")) / 2
    clean = [(start + .1, 0, 0), (mid, 0, 0), (mid, 0, gap)]
    dirty = [(mid, 0, radius - .2), (top + .5, 0, 0)]
    count = int(SERIES["inlet_hole_count"].value)
    for i in range(count):
        a = 2 * math.pi * (i + .5) / count
        r = mm("inlet_hole_pcd") / 2
        dirty.append((start + .1, r * math.sin(a), -r * math.cos(a)))
        _, y, z = dirty[-1]
        probe = bd.Pos(plate.min.X, y, z) * bd.Rot(Y=90) * bd.Cylinder(
            mm("inlet_hole_d") / 2 - .01, 2 * plate.size.X + 1)
        if parts["canister_base"].intersect(probe) is not None:
            raise ValueError(f"blocked inlet {i}")
    check_separation(spaces, clean, dirty)
    gauge = bd.Rot(Y=90) * bd.Cylinder(mm("outlet_bore") / 2 - .01, 2 * mm("stud_length"))
    if stud.intersect(gauge) is not None:
        raise ValueError("blocked return stud")
    return dict(inlets=count, separate_spaces=len(spaces))


def check_separation(spaces, clean, dirty):
    if len(spaces) == 2:
        for inside, outside in (spaces, spaces[::-1]):
            if all(inside.is_inside(p) for p in clean) and all(outside.is_inside(p) for p in dirty):
                return
    raise ValueError("blocked passage or shortcut around filter media")


def check_variant(number):
    import build123d as bd
    from accessories.champion_oil_filter.geometry import build_filter, seal_port
    from engines.lycoming_io320_b1a.subassemblies import oil_filter_bypass as adapter

    port = seal_port(number)
    if (port.frame.origin != (0, 0, 0) or port.frame.z_axis != (-1, 0, 0)
            or port.standard != f"3/4-16 UNF-{VARIANTS[number].thread_class}"):
        raise ValueError(f"{number} seal interface changed")
    report = {}
    for cutaway in (False, True):
        model = build_filter(number, cutaway=cutaway)
        parts = {part.label: part for part in model.children}
        if len(parts) != len(model.children) or any(not p.is_valid or p.volume <= 0 for p in parts.values()):
            raise ValueError(f"{number} invalid or duplicate part")
        if cutaway:
            if parts.keys() != intact.keys():
                raise ValueError(f"{number} changed part identity in cutaway")
            for key in ("spin_on_canister", "filter_media_study", "perforated_center_tube_envelope"):
                if not math.isclose(parts[key].volume / intact[key].volume, .75, abs_tol=.001):
                    raise ValueError(f"{number} {key} quarter section changed")
            continue
        intact = parts
        stud = parts.get("canister_base_threaded_stud")
        if (stud is not None) != (VARIANTS[number].thread_class == "2A"):
            raise ValueError(f"{number} wrong stud configuration")
        report = check_dimensions(number,
            length=parts["canister_wrench_nut"].bounding_box().max.X,
            diameter=parts["spin_on_canister"].bounding_box().size.Y,
            seal_x=parts["filter_base_seal"].bounding_box().min.X,
            stud_length=-stud.bounding_box().min.X if stud is not None else 0.)
        report["parts_per_view"] = len(parts)
        if number in APPLICATIONS.values():
            report["normal_flow"] = check_flow_spaces(parts)
            deck = adapter.build_adapter()
            pose = bd.Pos(Z=adapter.FILTER_DECK_Z) * bd.Rot(Y=-90)
            for key in ("filter_base_seal", "canister_base_threaded_stud"):
                common = deck.intersect(pose * parts[key])
                volume = sum(s.volume for s in common.solids()) if common is not None else 0.
                if volume > .0001:
                    raise ValueError(f"{number} {key} overlaps adapter by {volume} mm³")
            report["adapter_pairs_checked"] = 2
    return report


if __name__ == "__main__":
    for number in VARIANTS:
        print(json.dumps({number: check_variant(number)}), flush=True)
