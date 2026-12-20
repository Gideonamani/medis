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
