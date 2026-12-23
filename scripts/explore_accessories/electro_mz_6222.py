"""Electro MZ-6222 starter, issue #106.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

from accessory_motion import Accessory, Move, path, Slide, Spin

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
    cycle_s=4.0 * 11 / 6,  # Keep the original six-turn, four-second average drive speed.
    # One full repeat of the illustrative 11:37 pair closes both shaft orientations.
    spins=(
        Spin(r"_(drive_gear|drive_shaft|overrunning_clutch|sliding_pinion)$", (0, 0, 16), (1, 0, 0), 11, _MZ_KEYS),
        Spin(r"_(armature_(shaft|core|windings|pinion)|commutator)$", (0, 0, 0), (1, 0, 0), 37, _MZ_KEYS),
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

ACCESSORIES = (STARTER,)
