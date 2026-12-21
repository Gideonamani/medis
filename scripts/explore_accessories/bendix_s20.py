"""Bendix S-20 (S4LN-21) magneto, issue #103.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

from accessory_motion import Accessory, Move, path, Spin, Vec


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

ACCESSORIES = (BENDIX,)
