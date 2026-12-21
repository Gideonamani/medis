"""Champion CH48111-1 and CH48110-1 oil filters, issue #105.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

from accessory_motion import Accessory, Move, Slide

# Champion CH48000 spin-on filters: seal face at X = 0, can along +X. The anti-drainback valve lifts off the inlet
# holes when oil pressure arrives and reseats when the engine stops.
def _filter(part_number: str, engine: str, length: str) -> Accessory:
    slug = part_number.lower()
    return Accessory(
        model_id=f"champion-{slug}-oil-filter",
        title=f"Champion {part_number} oil filter",
        issue=105,
        build="accessories.champion_oil_filter.geometry:build_filter_parts",
        kwargs={"part_number": part_number, "cutaway": False},
        sources=("accessories/champion_oil_filter/geometry.py", "accessories/champion_oil_filter/spec.py"),
        groups=(
            (r"^(filter_base_seal|canister_base)", "base", "Base, seal and threaded stud"),
            (r"^(spin_on_canister|canister_wrench_nut)", "can", "Can and label"),
            (r".", "element", "Filter element and valves"),
        ),
        slides=(Slide(r"^filter_anti_drainback$", (1.5, 0, 0), ((0, 0), (0.2, 1), (0.8, 1), (1, 0))),),
        cycle_s=4.0,
        operating_note=("The anti-drainback valve lifts off the inlet holes as oil pressure arrives and reseats at "
                        "shutdown. The lift is illustrative."),
        explode=(
            Move(r"^filter_base_seal$", (-25, 0, 0), 0.0, 0.25),
            Move(r"^canister_base_threaded_stud$", (-55, 0, 0), 0.0, 0.3),
            Move(r"^(spin_on_canister($|_tab_plate|_label_)|canister_wrench_nut)", (180, 0, 0), 0.25, 0.65),
            Move(r"^filter_dome_spring$", (150, 0, 0), 0.6, 1.0),
            Move(r"^filter_closed_end_cap$", (130, 0, 0), 0.6, 1.0),
            Move(r"^filter_media_study$", (110, 0, 0), 0.6, 1.0),
            Move(r"^perforated_center_tube_envelope$", (90, 0, 0), 0.6, 1.0),
            Move(r"^filter_inlet_end_cap$", (70, 0, 0), 0.6, 1.0),
            Move(r"^filter_anti_drainback$", (50, 0, 0), 0.6, 1.0),
        ),
        explode_note="Seal and stud off the base, the can off the element, then the element apart.",
        scope=f"Champion {part_number} spin-on oil filter ({engine}). Reconstructed teaching geometry.",
        registry={
            "name": f"Champion {part_number} Oil Filter",
            "designation": f"Champion {part_number} · spin-on, {length}",
            "evidenceTier": "reconstructed",
            "summary": (f"Standalone Champion {part_number} spin-on oil filter for the {engine}, with its seal, "
                        "threaded stud, can, pleated element and anti-drainback valve, opened and taken apart."),
            "engineeringScope": f"Champion CH48000-series catalogue record {part_number}.",
            "sourcePath": "accessories/champion_oil_filter/",
            "productionTarget": f"4212PistonEngine / champion-{slug}-oil-filter",
            "defaultView": {"azimuthDeg": 210, "elevationDeg": 20, "distanceScale": 2.2},
        },
    )


FILTER_D2J = _filter("CH48111-1", "O-320-D2J", "5.73 in can")
FILTER_IO320 = _filter("CH48110-1", "IO-320-B1A", "4.48 in can")

ACCESSORIES = (FILTER_D2J, FILTER_IO320)
