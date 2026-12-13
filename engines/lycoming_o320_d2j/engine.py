"""O-320-D2J variant engine geometry delegating to Phase 2 high-fidelity subassemblies."""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_o320_d2j import interfaces as I, ports as P
from engines.lycoming_o320_d2j.subassemblies import (
    accessories_and_plumbing,
    carburetor_ma4spa,
    oil_sump_lw10828,
)


def carb_inlet():
    return carburetor_ma4spa.carb_inlet()


def build_sump():
    return list(oil_sump_lw10828.sump_components())


def build_carburetor():
    return carburetor_ma4spa.carburetor_components()


def build_induction_runners():
    return accessories_and_plumbing.build_intake_runners_and_hardware()


def ignition_pickup(number, upper):
    """Magneto tower feeding one plug: the standard Lycoming wiring diagram (60297-30 Fig. 5-1; 60294-7 Fig. 4-7).

    Each magneto's upper leads go to its own bank and its lower leads cross to the other bank. Before #70 this
    followed the optional diagram (Fig. 5-2 / 4-8, upper leads crossed), citing D2065-3-13 §11A-8, which is not
    in the archived extracts (`unresolved` until that page is read).
    """
    bank = I.CYLINDERS[number].bank_sign
    magneto_side = bank if upper else -bank
    y, z, _ = P.magneto_mounts_yzc()[0 if magneto_side > 0 else 1]
    return bd.Vector(I.X_ACCESSORY_BACK - 78.2, y + (8 if number < 3 else -8), z + (9 if upper else -9))


def build_accessory_envelopes():
    return [
        *accessories_and_plumbing.build_dual_slick_4251(),
        *accessories_and_plumbing.build_bracketed_alternator(),
        *accessories_and_plumbing.build_oil_drainback_tubes(),
    ]


def d2j_parts():
    return [
        *build_sump(),
        *build_carburetor(),
        *build_induction_runners(),
        *build_accessory_envelopes(),
    ]


@model
def o320_d2j_delta():
    return bd.Compound(label="O-320-D2J variant geometry", children=d2j_parts())


if __name__ == "__main__":
    o320_d2j_delta()
