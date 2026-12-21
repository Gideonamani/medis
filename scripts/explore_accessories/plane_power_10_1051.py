"""Plane-Power 10-1051 alternator, issue #107.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

from accessory_motion import Accessory, Move, path, Spin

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

ACCESSORIES = (ALTERNATOR,)
