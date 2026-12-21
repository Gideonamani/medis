"""Champion Slick 4373 magneto, issue #104.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

from accessory_motion import Accessory, Move, path, Spin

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

ACCESSORIES = (SLICK,)
