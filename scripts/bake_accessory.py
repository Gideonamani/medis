#!/usr/bin/env python3
"""Bake a standalone accessory component for the Preview Lab Explore library (issues #102 to #107).

    python scripts/bake_preview_model.py --model slick-4373-magneto --out build/preview-bake

Each accessory in ACCESSORIES is built from its own geometry module, in its own local frame, and baked with two clips:

- `operating-cycle`: the parts that move when the accessory works, turning about their shafts or sliding;
- `exploded`: the parts pulled apart in stages along a clear path. Reassembly is the same clip played in reverse
  by the viewer (`reverse: true`), which AGENTS.md accepts only when the path is clear both ways, so the bake
  samples the path (`explode_path_report`) and refuses one where a part runs into another.

The motions are teaching overviews: directions, speeds and the explode order are illustrative, not service data.
This module imports only the standard library at the top, because `scripts/preview_freshness.py` and
`scripts/update_preview_registry.py` read ACCESSORIES without the CAD toolchain.
"""

from __future__ import annotations

import importlib
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

Vec = tuple[float, float, float]


@dataclass(frozen=True)
class Spin:
    """Parts matching `pattern` turn about the axis through `point` (CAD mm) along `axis`, `turns` per cycle.
    `speed` gives (cycle fraction, share of full speed) keyframes; the angle is its integral."""
    pattern: str
    point: Vec
    axis: Vec
    turns: float
    speed: tuple[tuple[float, float], ...] = ((0.0, 1.0), (1.0, 1.0))


@dataclass(frozen=True)
class Slide:
    """Parts matching `pattern` move by `vector` (CAD mm) times the keyframed share."""
    pattern: str
    vector: Vec
    keys: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class Move:
    """In the exploded clip, parts matching `pattern` travel `vector` (CAD mm) between clip fractions start and end.
    A path with corners gives `via`: (fraction, offset) keys after `start`, the last one being `end` and `vector`."""
    pattern: str
    vector: Vec
    start: float = 0.0
    end: float = 1.0
    via: tuple[tuple[float, Vec], ...] = ()

    def keys(self) -> list[tuple[float, Vec]]:
        keys = [(self.start, (0.0, 0.0, 0.0)), *self.via, (self.end, tuple(self.vector))]
        if any(b[0] < a[0] for a, b in zip(keys, keys[1:])):
            raise ValueError(f"{self.pattern}: explode keys must not go back in time")
        return keys


def path(pattern: str, *keys: tuple[float, Vec]) -> Move:
    """A move through (fraction, offset) keys; the part is assembled before the first key."""
    (start, first), *rest = keys
    if first != (0, 0, 0):
        raise ValueError("A path starts from the assembled position")
    return Move(pattern, rest[-1][1], start, rest[-1][0], tuple(rest[:-1]))


@dataclass(frozen=True)
class Accessory:
    model_id: str
    title: str
    issue: int
    build: str  # "module:function"
    kwargs: dict = field(default_factory=dict)
    sources: tuple[str, ...] = ()  # the geometry files, for preview freshness
    groups: tuple[tuple[str, str, str], ...] = ()  # (pattern, group id, label); first match wins
    spins: tuple[Spin, ...] = ()
    slides: tuple[Slide, ...] = ()
    cycle_s: float = 4.0
    operating_note: str = ""
    explode: tuple[Move, ...] = ()
    explode_s: float = 6.0
    explode_note: str = ""
    scope: str = ""
    tolerance: float = 0.08
    registry: dict = field(default_factory=dict)

    @property
    def entry_points(self) -> tuple[str, ...]:
        return ("scripts/bake_accessory.py", *self.sources)


def _first(rules, name: str):
    for rule in rules:
        if re.search(rule.pattern if hasattr(rule, "pattern") else rule[0], name):
            return rule
    return None


# --- the accessories -------------------------------------------------------------------------------------------------

DISCLAIMER = ("Educational reconstruction for maintenance training. Motions are illustrative teaching overviews; "
              "not for airworthiness, overhaul or maintenance certification.")

def _pc(*items: str) -> str:
    """A pattern for PC-303 Fig. 24 items: "24" is every item 24 part, "31.3" only the third item 31 part."""
    alts = [rf"pc303_{n}_.*_{i}$" if "." in item else rf"pc303_{item}_"
            for item in items for n, _, i in [item.partition(".")]]
    return "|".join(alts)


def _bendix_unit(pattern: str, apart: Vec = (0, 0, 0), t0: float = 0.46, t1: float = 0.6) -> Move:
    """The distributor housing and everything on it lift 60 mm, move 110 mm aside, then come apart by `apart`
    between clip fractions t0 and t1."""
    lift, aside = (0, 0, 60), (110, 0, 60)
    if apart == (0, 0, 0):
        return path(pattern, (0.1, (0, 0, 0)), (0.28, lift), (0.42, aside))
    end = tuple(a + b for a, b in zip(aside, apart))
    return path(pattern, (0.1, (0, 0, 0)), (0.28, lift), (0.42, aside), (t0, aside), (t1, end))


# Bendix S4LN-21: drive end at -Z, breaker and distributor end at +Z, magnet shaft on the Z axis, distributor gear axle
# at X = 27. The distributor gear has twice the teeth of the magnet gear, so it turns at half speed the other way.
_BENDIX_ROTOR = _pc("06", "07", "08", "09.1", "10", "11", "12", "13", "14", "15", "16")
_BENDIX_IMPULSE = _pc("09.2", "09.3", "49", "50", "51", "52", "53", "54", "55", "56")
BENDIX = Accessory(
    model_id="bendix-s20-magneto",
    title="Bendix S-20 magneto",
    issue=103,
    build="accessories.bendix_s20.geometry:build_bendix_s20",
    sources=("accessories/bendix_s20/geometry.py", "accessories/bendix_s20/catalog.py",
             "accessories/slick_4373/geometry.py", "accessories/slick_4373/spec.py"),
    groups=(
        (_BENDIX_IMPULSE, "impulse", "Impulse coupling"),
        (_BENDIX_ROTOR + "|" + _pc("42"), "rotor", "Rotating magnet and bearings"),
        (_pc("03", "04", "05.1", "05.2"), "coil", "Ignition coil"),
        (_pc(*map(str, range(17, 29))), "distributor", "Distributor"),
        (_pc(*map(str, range(29, 42)), "05.3"), "breaker", "Breaker and capacitor"),
        (r".", "housing", "Housing"),
    ),
    spins=(
        Spin(_BENDIX_ROTOR, (0, 0, 0), (0, 0, -1), 2),
        Spin(_BENDIX_IMPULSE, (0, 0, 0), (0, 0, -1), 2),
        Spin(_pc("24", "25", "26", "27"), (27, 0, 0), (0, 0, -1), -1),
    ),
    operating_note=("The magnet, its gear and the breaker cam turn with the impulse coupling; the large distributor "
                    "gear turns at half speed the other way. Direction is illustrative."),
    explode=(
        # 1. Impulse coupling off the drive end, outermost part first.
        Move(_pc("55", "56"), (0, 0, -150), 0.0, 0.3),
        Move(_pc("54"), (0, 0, -130), 0.0, 0.3),
        Move(_pc("53"), (0, 0, -115), 0.0, 0.3),
        Move(_pc("52"), (0, 0, -100), 0.0, 0.3),
        Move(_pc("51"), (0, 0, -85), 0.0, 0.3),
        Move(_pc("50"), (0, 0, -70), 0.12, 0.32),
        # Woodruff keys sit in pockets in the shaft, so each lifts out sideways once the parts over it are off.
        Move(_pc("09.3"), (0, 25, 0), 0.08, 0.12),
        Move(_pc("09.2"), (0, 25, 0), 0.33, 0.43),
        Move(_pc("49"), (0, 0, -55), 0.12, 0.32),
        # 2. The distributor housing lifts off with the breaker, cover and distributor and moves aside. There the
        #    cover comes off the top, the gear, block and capacitor drop out of the open bottom.
        _bendix_unit(_pc("41"), (0, 0, 120), 0.44, 0.54),
        _bendix_unit(_pc("05.3"), (0, 0, 112), 0.44, 0.54),
        _bendix_unit(_pc("40"), (0, 0, 104), 0.44, 0.54),
        _bendix_unit(_pc("39"), (0, 0, 96), 0.44, 0.54),
        _bendix_unit(_pc("38"), (0, 0, 88), 0.44, 0.54),
        _bendix_unit(_pc("37"), (0, 0, 80), 0.44, 0.54),
        _bendix_unit(_pc("36"), (0, 0, 70), 0.44, 0.54),
        _bendix_unit(_pc("28"), (0, 0, 90), 0.44, 0.54),
        _bendix_unit(_pc("23"), (0, 0, 70), 0.44, 0.54),
        _bendix_unit(_pc("20"), (0, 0, 60), 0.44, 0.54),
        _bendix_unit(_pc("35"), (0, 0, 50), 0.54, 0.64),
        _bendix_unit(_pc("34"), (0, 0, 44), 0.54, 0.64),
        _bendix_unit(_pc("33"), (0, 0, 38), 0.54, 0.64),
        _bendix_unit(_pc("31.1", "31.2"), (0, 0, 30), 0.54, 0.64),
        _bendix_unit(_pc("30"), (0, 0, 24), 0.54, 0.64),
        _bendix_unit(_pc("29"), (0, 0, 18), 0.54, 0.64),
        _bendix_unit(_pc("27"), (0, 0, -60), 0.5, 0.6),
        _bendix_unit(_pc("24"), (0, 0, -45), 0.5, 0.6),
        _bendix_unit(_pc("31.3", "32"), (0, 0, -42), 0.58, 0.68),
        _bendix_unit(_pc("21"), (0, 0, -38), 0.6, 0.7),
        _bendix_unit(_pc("22", "25", "26"), (0, 0, -36), 0.6, 0.7),
        _bendix_unit(_pc("19"), (0, 0, -26), 0.64, 0.74),
        _bendix_unit(_pc("17", "18")),
        # 3. Coil straight up out of the housing, the gear-end parts off the shaft, then the magnet itself.
        Move(_pc("05.1", "05.2"), (0, 0, 70), 0.45, 0.7),
        Move(_pc("04"), (0, 0, 60), 0.45, 0.7),
        Move(_pc("03"), (0, 0, 50), 0.45, 0.7),
        Move(_pc("16"), (0, 0, 135), 0.5, 0.75),
        Move(_pc("15"), (0, 0, 130), 0.5, 0.75),
        Move(_pc("14"), (0, 0, 125), 0.5, 0.75),
        Move(_pc("10", "09.1"), (0, 0, 120), 0.5, 0.75),
        Move(_pc("11"), (0, 0, 115), 0.5, 0.75),
        Move(_pc("12"), (0, 0, 110), 0.5, 0.75),
        Move(_pc("06", "07", "08", "13"), (0, 0, 95), 0.75, 0.95),
        # 4. Identification plate off the side.
        Move(_pc("58"), (0, 45, 0), 0.85, 1.0),
        Move(_pc("57"), (0, 30, 0), 0.85, 1.0),
    ),
    explode_note=("Impulse coupling off, the distributor housing lifted aside and taken apart, then the coil and the "
                  "rotating magnet."),
    scope="Bendix S4LN-21 (LW-51360-37) magneto after Lycoming PC-303 Fig. 24. Reconstructed teaching geometry.",
    registry={
        "name": "Bendix S-20 Magneto",
        "designation": "Bendix S4LN-21 · P/N 10-51360-37",
        "evidenceTier": "reconstructed",
        "summary": ("Standalone Bendix S-20 (S4LN-21) magneto with its impulse coupling, rotating magnet, ignition "
                    "coil, breaker and distributor, shown turning and taken apart."),
        "engineeringScope": "Lycoming PC-303 Fig. 24 internal hardware; component variant bendix:10-51360-37.",
        "sourcePath": "accessories/bendix_s20/",
        "productionTarget": "4212PistonEngine / bendix-s20-magneto",
        "defaultView": {"azimuthDeg": 40, "elevationDeg": 20, "distanceScale": 2.3},
    },
)

# Slick 4373: drive end at -Z, harness end at +Z, rotor shaft on the Z axis, distributor gear at X = 25.
_SLICK_ROTOR = r"^(rotor_shaft|permanent_magnet_rotor|two_lobe_cam|rotor_drive_gear|impulse_drum|drive_nose|retaining_nut|impulse_flat_spring|flyweight_(left|right))$"
SLICK = Accessory(
    model_id="slick-4373-magneto",
    title="Slick 4373 magneto",
    issue=104,
    build="accessories.slick_4373.geometry:build_slick_4373",
    sources=("accessories/slick_4373/geometry.py", "accessories/slick_4373/spec.py"),
    groups=(
        (r"^(impulse_drum|drive_nose|retaining_nut|impulse_flat_spring|flyweight_)", "impulse", "Impulse coupling"),
        (r"^(rotor_shaft|permanent_magnet_rotor|two_lobe_cam|rotor_drive_gear)$", "rotor", "Magnetic rotor"),
        (r"^(coil_|laminated_|breaker_|fixed_breaker|condenser|p_lead)", "coil", "Coil, breaker and condenser"),
        (r"^(distributor_(insulator|gear|electrode)|output_terminal_)", "distributor", "Distributor"),
        (r".", "housing", "Frame and cover"),
    ),
    spins=(
        Spin(_SLICK_ROTOR, (0, 0, 0), (0, 0, -1), 2),
        Spin(r"^distributor_(gear|electrode)$", (25, 0, 0), (0, 0, -1), -1),
    ),
    operating_note=("The rotor, cam and impulse coupling turn on the drive shaft; the distributor gear turns at half "
                    "speed the other way. Direction is illustrative."),
    explode=(
        Move(r"^retaining_nut$", (0, 0, -120), 0.0, 0.3),
        Move(r"^drive_nose$", (0, 0, -105), 0.0, 0.3),
        Move(r"^impulse_drum$", (0, 0, -85), 0.0, 0.3),
        Move(r"^impulse_flat_spring$", (0, 0, -60), 0.05, 0.35),
        Move(r"^flyweight_", (0, 0, -45), 0.05, 0.35),
        Move(r"^cover_fastener_", (0, 0, 170), 0.1, 0.4),
        # The insulator and its terminals come out through the cover's harness opening ahead of the cover.
        Move(r"^(distributor_insulator|output_terminal_\d)$", (0, 0, 190), 0.12, 0.37),
        Move(r"^distributor_housing$", (0, 0, 150), 0.2, 0.5),
        Move(r"^p_lead_terminal$", (0, 0, 105), 0.45, 0.65),
        Move(r"^condenser_body$", (0, 0, 90), 0.45, 0.65),
        Move(r"^distributor_electrode$", (0, 0, 80), 0.6, 0.8),
        Move(r"^distributor_gear$", (0, 0, 70), 0.6, 0.8),
        Move(r"^(coil_winding_pack|laminated_coil_core)$", (0, 0, 55), 0.7, 0.9),
        path(r"^fixed_breaker_contact$", (0.75, (0, 0, 0)), (0.82, (0, 8, 0)), (0.95, (0, 8, 45))),
        path(r"^breaker_arm$", (0.75, (0, 0, 0)), (0.82, (0, 8, 0)), (0.95, (0, 8, 40))),
        Move(r"^data_plate$", (0, 30, 0), 0.85, 1.0),
    ),
    explode_note="Impulse coupling off the drive end, then the distributor block, cover, condenser, gear and coil off the top.",
    scope="Champion Slick 4373 magneto. Reconstructed teaching geometry.",
    registry={
        "name": "Slick 4373 Magneto",
        "designation": "Champion Slick 4373 · impulse coupled",
        "evidenceTier": "reconstructed",
        "summary": ("Standalone Slick 4373 magneto with its impulse coupling, magnetic rotor, coil, breaker and "
                    "distributor, shown turning and taken apart."),
        "engineeringScope": "Slick 4300-series magneto, component variant champion:slick-4300/4373.",
        "sourcePath": "accessories/slick_4373/",
        "productionTarget": "4212PistonEngine / slick-4373-magneto",
        "defaultView": {"azimuthDeg": 40, "elevationDeg": 20, "distanceScale": 2.3},
    },
)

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

# Electro MZ-6222: drive nose along +X, motor on the X axis, drive shaft and pinion on Y = 0, Z = 16, window turned
# toward the crank. The 11-tooth armature pinion drives a 37-tooth internal gear on the drive shaft, so the armature
# turns 37/11 times for each drive shaft turn, the same way round.
_MZ_WINDOW = (0.0, -math.sin(math.radians(21.6)), math.cos(math.radians(21.6)))
_MZ_KEYS = ((0, 0), (0.15, 1), (0.75, 1), (0.9, 0), (1, 0))
_MZ_ARMATURE = r"_(armature_(shaft|core|windings|pinion|bearing_plate|front_bearing)|commutator)$"
STARTER = Accessory(
    model_id="electro-mz-6222-starter",
    title="Electro MZ-6222 starter",
    issue=106,
    build="accessories.electro_mz_6222_detail.geometry:build_starter_detailed",
    sources=("accessories/electro_mz_6222_detail/geometry.py", "accessories/electro_mz_6222/geometry.py",
             "engines/lycoming_io320_b1a/interfaces.py", "engines/lycoming_io320_b1a/spec.py"),
    groups=(
        (r"_(drive_gear|drive_shaft|drive_shaft_bushing|drive_bearing|overrunning_clutch|sliding_pinion)$",
         "drive", "Reduction gear, drive shaft and pinion"),
        (_MZ_ARMATURE, "armature", "Armature"),
        (r"_(brush_plate|brush_holders|carbon_brush_\d|brush_spring_\d)$", "brushes", "Brush gear"),
        (r"_(motor_can|field_magnet_\d|through_bolt_\d|brush_cap|rear_armature_bearing|terminal_\w+)$",
         "motor", "Motor can, magnets and terminal"),
        (r".", "housing", "Drive housing and flange bolts"),
    ),
    spins=(
        Spin(r"_(drive_gear|drive_shaft|overrunning_clutch|sliding_pinion)$", (0, 0, 16), (1, 0, 0), 6, _MZ_KEYS),
        Spin(r"_(armature_(shaft|core|windings|pinion)|commutator)$", (0, 0, 0), (1, 0, 0), 6 * 37 / 11, _MZ_KEYS),
    ),
    slides=(Slide(r"_(overrunning_clutch|sliding_pinion)$", (17, 0, 0),
                  ((0, 0), (0.15, 1), (0.8, 1), (0.95, 0), (1, 0))),),
    operating_note=("The armature spins inside its magnets and turns the drive shaft through the internal gear, "
                    "about 3.4 to 1. The pinion slides out through the window to the ring gear, then springs back "
                    "once the engine starts. Travel, ratio and internals are illustrative."),
    explode=(
        Move(r"_flange_bolt_\d$", (40, 0, 0), 0.0, 0.2),
        Move(r"_flange_nut_\d$", (-30, 0, 0), 0.0, 0.2),
        Move(r"_terminal_nut$", (-260, 0, 0), 0.0, 0.3),
        Move(r"_terminal_post$", (-240, 0, 0), 0.0, 0.3),
        Move(r"_terminal_insulator$", (-225, 0, 0), 0.0, 0.3),
        Move(r"_through_bolt_\d$", (-300, 0, 0), 0.0, 0.25),
        Move(r"_(brush_cap|rear_armature_bearing)$", (-190, 0, 0), 0.05, 0.3),
        Move(r"_(brush_plate|brush_holders|carbon_brush_\d|brush_spring_\d)$", (-150, 0, 0), 0.1, 0.35),
        path(r"_(motor_can|field_magnet_\d)$", (0.25, (0, 0, 0)), (0.45, (-130, 0, 0)), (0.6, (-130, 0, -110))),
        Move(_MZ_ARMATURE, (-130, 0, 0), 0.6, 0.8),
        Move(r"_drive_bearing$", (110, 0, 0), 0.3, 0.7),
        Move(r"_drive_shaft$", (140, 0, 0), 0.3, 0.6),
        path(r"_(overrunning_clutch|sliding_pinion)$", (0.6, (0, 0, 0)), (0.75, (17, 0, 0)),
             (1.0, (17, 60 * _MZ_WINDOW[1], 60 * _MZ_WINDOW[2]))),
    ),
    explode_note=("Flange bolts and terminal off, through-bolts and brush cap out the back, then the brush gear, the "
                  "can with its magnets, and the armature. The drive shaft leaves through the nose and the pinion out "
                  "of the window; the drive gear stays in its chamber, seen from behind."),
    scope=("Electro MZ-6222 starter: photo-derived exterior with illustrative internals (motor, brushes, 11/37 "
           "internal reduction, overrunning clutch, bolts); no section drawing or parts list was found."),
    tolerance=0.12,
    registry={
        "name": "Electro MZ-6222 Starter",
        "designation": "Electro MZ-6222 · 12 V geared starter",
        "evidenceTier": "reconstructed",
        "summary": ("Standalone Electro MZ-6222 starter with its motor, brush gear, reduction gear, clutch and "
                    "sliding pinion, shown cranking and taken apart."),
        "engineeringScope": ("Photo-derived MZ-6222 exterior with illustrative internals; component variant "
                             "electro:mz/MZ-6222."),
        "sourcePath": "accessories/electro_mz_6222_detail/",
        "productionTarget": "4212PistonEngine / electro-mz-6222-starter",
        "defaultView": {"azimuthDeg": 35, "elevationDeg": 20, "distanceScale": 2.2},
    },
)

# Plane-Power 10-1051: pulley at +Z, slip-ring end at -Z, rotor on the Z axis.
_PP_ROTOR = r"^(single_v_belt_pulley|pulley_retaining_nut|rotor_shaft|drive_end_cooling_fan_proxy|rear_cooling_fan_proxy|rotor_field_winding_proxy|(drive_end|rear)_claw_poles_proxy|field_slip_ring_(a|b)_proxy)$"
ALTERNATOR = Accessory(
    model_id="plane-power-10-1051-alternator",
    title="Plane-Power 10-1051 alternator",
    issue=107,
    build="accessories.plane_power_10_1051.geometry:build_alternator",
    sources=("accessories/plane_power_10_1051/geometry.py",
             "engines/lycoming_io320_b1a/subassemblies/rsa_5ad1.py"),
    groups=(
        (_PP_ROTOR, "rotor", "Rotor, fans and pulley"),
        (r"^(laminated_stator_core|stator_winding_packet_)", "stator", "Stator"),
        (r"^(field_brush|rectifier|output_stud|field_terminal)", "electrical", "Brushes, rectifier and terminals"),
        (r".", "housing", "Frames and fasteners"),
    ),
    spins=(Spin(_PP_ROTOR, (0, 0, 0), (0, 0, -1), 3),),
    operating_note=("The pulley turns the rotor, its claw poles, fans and slip rings inside the stator. "
                    "Direction and speed are illustrative."),
    explode=(
        Move(r"^pulley_retaining_nut$", (0, 0, 185), 0.0, 0.2),
        Move(r"^single_v_belt_pulley$", (0, 0, 150), 0.0, 0.2),
        *(path(rf"^case_closing_(nut|washer)_{i}$", (0.0, (0, 0, 0)), (0.12, (0, 0, -30)),
               (0.22, (40 * ux, 40 * uy, -30)))
          for i, (ux, uy) in ((1, (-0.975, -0.223)), (2, (0.945, 0.328)))),
        Move(r"^(rear_rectifier_vent_cover|field_terminal_)", (0, 0, -180), 0.25, 0.45),
        Move(r"^(rear_slip_ring_end_cast_frame|field_brush_holder_proxy|rectifier_heat_sink_proxy|output_stud)",
             (0, 0, -130), 0.45, 0.62),
        Move(r"^(field_slip_ring_(a|b)_proxy|rear_bearing_proxy|rear_cooling_fan_proxy)$", (0, 0, -96), 0.62, 0.8),
        Move(r"^(laminated_stator_core|stator_winding_packet_|frame_join_register)", (0, 0, -95), 0.8, 1.0),
        # The through-studs stay in the drive-end frame; the slip-ring end frame comes off over them.
        Move(r"^(front_drive_end_cast_frame|drive_end_bearing_proxy|case_closing_stud_)", (0, 0, 100), 0.8, 1.0),
    ),
    explode_note="Pulley and stud nuts off, the slip-ring end frame, slip rings and rear fan off, then the stator and the drive-end frame.",
    scope="Plane-Power 10-1051 alternator, standalone prototype after drawing 14-3001 Rev. A and photographs.",
    tolerance=0.12,
    registry={
        "name": "Plane-Power 10-1051 Alternator",
        "designation": "Plane-Power 10-1051 · belt-driven alternator",
        "evidenceTier": "reconstructed",
        "summary": ("Standalone Plane-Power 10-1051 alternator with its pulley, claw-pole rotor, stator, fans, slip "
                    "rings and rectifier, shown turning and taken apart."),
        "engineeringScope": "Plane-Power drawing 14-3001 Rev. A and photographs; standalone prototype study.",
        "sourcePath": "accessories/plane_power_10_1051/",
        "productionTarget": "4212PistonEngine / plane-power-10-1051-alternator",
        "defaultView": {"azimuthDeg": 35, "elevationDeg": 22, "distanceScale": 2.2},
    },
)

ACCESSORIES: dict[str, Accessory] = {
    a.model_id: a for a in (BENDIX, SLICK, FILTER_D2J, FILTER_IO320, STARTER, ALTERNATOR)
}


def registry_entry(accessory: Accessory) -> dict:
    """A new Explore library card for an accessory's first bake. The bake fills in the files, metrics and clips."""
    return {
        "id": accessory.model_id,
        "name": accessory.registry["name"],
        "designation": accessory.registry["designation"],
        "category": "Accessory Component",
        "status": "Under Review",
        "evidenceTier": accessory.registry["evidenceTier"],
        "featured": False,
        "summary": accessory.registry["summary"],
        "engineeringScope": accessory.registry["engineeringScope"],
        "disclaimer": DISCLAIMER,
        "sourcePath": accessory.registry["sourcePath"],
        "trackingIssues": [accessory.issue],
        "productionTarget": accessory.registry["productionTarget"],
        "defaultView": accessory.registry["defaultView"],
    }


# --- motion maths (standard library) ---------------------------------------------------------------------------------

def to_gltf(v: Vec) -> Vec:
    """CAD millimetres (Z up) to glTF metres (Y up), as bake_web_motion.Bake.add_cad_mesh writes the meshes."""
    return (v[0] / 1000.0, v[2] / 1000.0, -v[1] / 1000.0)


def keyed(keys, t: float) -> float:
    """Piecewise-linear value of (time, value) keys at t."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0) if t1 > t0 else v1
    return keys[-1][1]


def spin_angles(spin: Spin, samples: int) -> list[float]:
    """Angle (radians) at each of samples + 1 evenly spaced cycle fractions: the integral of the speed keys."""
    steps = [i / samples for i in range(samples + 1)]
    speeds = [keyed(spin.speed, t) for t in steps]
    total = sum((a + b) / 2 for a, b in zip(speeds, speeds[1:])) / samples
    scale = spin.turns * math.tau / total if total else 0.0
    angles, acc = [0.0], 0.0
    for a, b in zip(speeds, speeds[1:]):
        acc += (a + b) / 2 / samples * scale
        angles.append(acc)
    return angles


def quaternion(axis: Vec, angle: float) -> tuple[float, float, float, float]:
    n = math.sqrt(sum(c * c for c in axis))
    s = math.sin(angle / 2) / n
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(angle / 2))


def rotate(q, p: Vec) -> Vec:
    x, y, z, w = q
    # v' = v + 2w (q x v) + 2 q x (q x v)
    cx, cy, cz = y * p[2] - z * p[1], z * p[0] - x * p[2], x * p[1] - y * p[0]
    ccx, ccy, ccz = y * cz - z * cy, z * cx - x * cz, x * cy - y * cx
    return (p[0] + 2 * (w * cx + ccx), p[1] + 2 * (w * cy + ccy), p[2] + 2 * (w * cz + ccz))


def operating_tracks(accessory: Accessory, names: dict[str, int], samples: int = 240):
    """glTF tracks (node, path, times, values, interpolation) for the operating clip."""
    times = [accessory.cycle_s * i / samples for i in range(samples + 1)]
    for name, node in names.items():
        spin = _first(accessory.spins, name)
        slide = _first(accessory.slides, name)
        if spin is None and slide is None:
            continue
        offsets = [(0.0, 0.0, 0.0)] * len(times)
        if slide is not None:
            d = to_gltf(slide.vector)
            offsets = [tuple(c * keyed(slide.keys, i / samples) for c in d) for i in range(samples + 1)]
        if spin is None:
            yield node, "translation", times, offsets, "LINEAR"
            continue
        axis, centre = to_gltf(spin.axis), to_gltf(spin.point)
        rotations = [quaternion(axis, a) for a in spin_angles(spin, samples)]
        translations = []
        for q, off in zip(rotations, offsets):
            r = rotate(q, centre)
            translations.append(tuple(c - rc + o for c, rc, o in zip(centre, r, off)))
        yield node, "rotation", times, rotations, "LINEAR"
        if any(any(abs(c) > 1e-9 for c in t) for t in translations):
            yield node, "translation", times, translations, "LINEAR"


def explode_offset(move: Move | None, fraction: float) -> Vec:
    if move is None:
        return (0.0, 0.0, 0.0)
    keys = move.keys()
    return tuple(keyed([(t, v[i]) for t, v in keys], fraction) for i in range(3))


def explode_tracks(accessory: Accessory, names: dict[str, int]):
    for name, node in names.items():
        move = _first(accessory.explode, name)
        if move is None:
            continue
        keys = sorted({0.0, 1.0, *(t for t, _ in move.keys())})
        times = [accessory.explode_s * k for k in keys]
        values = [to_gltf(explode_offset(move, k)) for k in keys]
        yield node, "translation", times, values, "LINEAR"


# --- CAD side --------------------------------------------------------------------------------------------------------

def build_parts(accessory: Accessory) -> list[tuple[str, object, tuple[float, float, float]]]:
    """(unique name, solid, sRGB colour) for every leaf solid the accessory's build returns."""
    module, func = accessory.build.split(":")
    sys.path.insert(0, str(ROOT))
    built = getattr(importlib.import_module(module), func)(**accessory.kwargs)
    out = []
    if isinstance(built, list):
        for name, shape, color in built:
            out.append((name, shape, _rgb(color)))
    else:
        for leaf in _leaves(built):
            out.append((leaf.label, leaf, _rgb(leaf.color)))
    names = [n for n, _, _ in out]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes or not all(names):
        raise ValueError(f"{accessory.model_id}: part names must be unique and non-empty: {dupes}")
    return out


def _leaves(shape):
    kids = list(getattr(shape, "children", None) or [])
    if not kids:
        return [shape]
    return [leaf for kid in kids for leaf in _leaves(kid)]


def _rgb(color) -> tuple[float, float, float]:
    if isinstance(color, str):
        h = color.lstrip("#")
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    if color is None:
        return (0.6, 0.62, 0.65)
    return tuple(float(c) for c in tuple(color)[:3])


def _label(name: str) -> str:
    text = re.sub(r"^pc303_(\d+)_", r"PC-303 item \1 ", name)
    text = re.sub(r"_(\d+)$", r" \1", text)
    text = text.replace("MZ_6222_", "MZ-6222 ").replace("_proxy", "").replace("_", " ")
    return text[:1].upper() + text[1:]


def explode_path_report(accessory: Accessory, parts, fractions=None, tolerance_mm3: float = 0.01) -> dict:
    """Sample the exploded path and list every pair that overlaps more than it does when assembled.

    Pairs that move together, or that never come near each other, are skipped. The result is a sampled check, not a
    continuous clearance proof."""
    import build123d as bd

    import gc

    if fractions is None:
        fractions = [i / 24 for i in range(25)]
    moves = {name: _first(accessory.explode, name) for name, _, _ in parts}
    shapes = {name: shape for name, shape, _ in parts}

    def placed(name, f):
        off = explode_offset(moves[name], f)
        return shapes[name] if off == (0.0, 0.0, 0.0) else shapes[name].moved(bd.Location(off))

    def boxes_touch(a, b, pad=0.05):
        amin, amax, bmin, bmax = tuple(a.min), tuple(a.max), tuple(b.min), tuple(b.max)
        return all(amin[i] - pad <= bmax[i] and bmin[i] - pad <= amax[i] for i in range(3))

    def overlap(a, b):
        if not boxes_touch(a.bounding_box(), b.bounding_box()):
            return 0.0
        try:
            common = a.intersect(b)
        except Exception:  # noqa: BLE001 - a failed boolean is reported, never ignored
            return float("nan")
        if common is None:
            return 0.0
        if hasattr(common, "volume"):
            return float(common.volume)
        return float(sum(getattr(s, "volume", 0.0) for s in common))

    names = list(shapes)
    baseline: dict[tuple[str, str], float] = {}
    worst: dict[tuple[str, str], tuple[float, float]] = {}
    pairs_checked = 0
    for f in fractions:
        current = {n: placed(n, f) for n in names}
        bbs = {n: s.bounding_box() for n, s in current.items()}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if moves[a] == moves[b] and f > 0:
                    continue
                if not boxes_touch(bbs[a], bbs[b]):
                    continue
                pairs_checked += 1
                vol = overlap(current[a], current[b])
                key = (a, b)
                if f == 0:
                    baseline[key] = vol
                    continue
                excess = vol - baseline.get(key, 0.0) if vol == vol else float("inf")
                if excess > tolerance_mm3 and excess > worst.get(key, (0, 0))[0]:
                    worst[key] = (excess, f)
        del current, bbs
        gc.collect()
    static = {f"{a} / {b}": round(v, 3) for (a, b), v in baseline.items() if v > tolerance_mm3}
    clashes = [{"pair": f"{a} / {b}", "excess_mm3": round(v, 3), "fraction": round(f, 3)}
               for (a, b), (v, f) in sorted(worst.items(), key=lambda kv: -kv[1][0])]
    return {"samples": len(fractions), "pairs_checked": pairs_checked, "tolerance_mm3": tolerance_mm3,
            "static_overlaps": static, "clashes": clashes, "clear": not clashes}


def bake(accessory: Accessory, name: str, out: Path, check_path: bool = True) -> tuple[Path, Path]:
    """Build, bake, optimize and verify one accessory. Returns the optimized GLB and its contract."""
    import build123d as bd

    sys.path.insert(0, str(ROOT / "scripts"))
    from bake_web_motion import Bake, digest, pack_glb
    from export_web import optimize
    from verify_4212_export import verify

    out.mkdir(parents=True, exist_ok=True)
    parts = build_parts(accessory)

    if check_path:
        path = explode_path_report(accessory, parts)
        (out / f"{name}.explode-path.json").write_text(json.dumps(path, indent=2) + "\n", encoding="utf-8")
        if not path["clear"]:
            raise ValueError(f"{accessory.model_id}: the exploded path is not clear, so reverse playback cannot stand "
                             f"for reassembly: {path['clashes'][:5]}")
        print(f"Exploded path clear: {path['samples']} samples, {path['pairs_checked']} pair checks", flush=True)

    # A static export for the thumbnail (OCCT reads it), as the engine bakes keep their .raw.glb.
    static = []
    for part_name, shape, rgb in parts:
        shape.label = part_name
        shape.color = bd.Color(*rgb)
        static.append(shape)
    bd.export_gltf(bd.Compound(label=accessory.title, children=static), str(out / f"{name}.raw.glb"), binary=True,
                   linear_deflection=0.1, angular_deflection=0.2)

    doc = {"asset": {"version": "2.0", "generator": "MEDIS scripts/bake_accessory.py"}, "buffers": [{}],
           "scenes": [{"nodes": []}], "scene": 0, "nodes": [], "meshes": [], "bufferViews": [], "accessors": [],
           "animations": []}
    model = Bake.for_existing_document(doc, bytearray(), [])
    group_ids = []
    for part_name, shape, rgb in parts:
        linear = [c ** 2.2 for c in rgb]
        mesh = model.add_cad_mesh([shape], linear, tolerance=accessory.tolerance, angular=0.2)
        group = _first(accessory.groups, part_name)
        gid = group[1] if group else "parts"
        if gid not in group_ids:
            group_ids.append(gid)
        model.add_or_replace_part(part_name, _label(part_name), gid, mesh, f"{accessory.title}: {_label(part_name)}.")

    model.clip("operating-cycle", "Operating mechanism", list(operating_tracks(accessory, model.names)), loop=True,
               note=accessory.operating_note)
    model.clip("exploded", "Exploded overview", list(explode_tracks(accessory, model.names)),
               note=accessory.explode_note)
    model.motions.append({"id": "reassembly", "label": "Reassembly overview", "clip": "exploded", "reverse": True,
                          "loop": False, "stages": [{"progress": 0, "label": "Back to the assembled position"}]})
    labels = {g[1]: g[2] for g in accessory.groups}
    contract = {"schema": "4212.animated-study/v1", "model": accessory.model_id,
                "scope": f"{accessory.scope} Illustrative teaching motions, not service data.",
                "groups": [{"id": g, "label": labels.get(g, g.title())} for g in group_ids],
                "parts": model.parts, "motions": model.motions}

    source = out / f"{name}.unopt.glb"
    source.write_bytes(pack_glb(model.doc, model.binary))
    result = optimize(source, out, name)
    if result["budget_violations"] or not result["roundTripExact"] or not result["trianglesUnchanged"]:
        raise ValueError(f"{accessory.model_id}: web optimization failed: {result}")
    glb, contract_path = out / f"{name}.glb", out / f"{name}-contract.json"
    contract["asset_sha256"] = digest(glb.read_bytes())
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    report = verify(glb, contract_path)
    if report["errors"]:
        raise ValueError(f"{accessory.model_id}: export verification failed: {report['errors']}")
    return glb, contract_path


if __name__ == "__main__":
    print(json.dumps({k: {"title": a.title, "issue": a.issue} for k, a in ACCESSORIES.items()}, indent=2))
