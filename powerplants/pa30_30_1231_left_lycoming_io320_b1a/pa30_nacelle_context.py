"""Piper PA-30 Twin Comanche (30-1231, left nacelle) Aft Nacelle & NACA 64_2A215 Wing Stub Context (Issue #9).

Replaces the legacy 7-point polygon wing stub and 3-ellipse aft nacelle in `firewall_forward.py`
with a smooth `NACA 64_2A215` (15% thickness ratio, 65.0 in chord, 5.0 deg dihedral, 2.0 deg
incidence at BL 58.75 in per Piper 753-645 Table II-I) wing stub, a smooth superelliptical aft
nacelle tailcone aft of `FIREWALL_X = -840.0 mm`, and a wing-to-nacelle fairing fillet.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_housing_datums as H
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_AFT_NACELLE as AFT,
    PA30_NACELLE as N,
)

SYSTEM_TAG = "airframe-context"
EXPLODE_VECTOR = (-260, 0, 0)  # xyz-ok: explode offset

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis

AIRFRAME_WHITE = "#e8ecf0"
TRIM_BLUE = "#1d3f6e"
FILLET_GRAY = "#d5dce3"


def _naca_64a215_coords(chord: float, thickness_ratio: float = 0.15, n_pts: int = 28) -> list[tuple[float, float]]:
    """Smooth analytic approximation to the NACA 64_2A215 modified-TE laminar airfoil (x_aft, z_up)."""
    # Cosine-clustered stations from LE (u=0) to TE (u=1)
    us = [0.5 * (1.0 - math.cos(math.pi * i / n_pts)) for i in range(n_pts + 1)]
    upper: list[tuple[float, float]] = []
    lower: list[tuple[float, float]] = []
    # Max thickness (~15% chord) near 40% chord (characteristic of 64-series laminar sections)
    # with straight A-series trailing edge (cusp removed) and gentle ~1.1% camber (design Cl = 0.2).
    for u in us:
        # Smooth 64-series thickness distribution peaking near u = 0.40 with finite TE thickness
        yt = (
            5.0
            * thickness_ratio
            * (0.2969 * math.sqrt(max(u, 0.0)) - 0.1160 * u - 0.3400 * u**2 + 0.2750 * u**3 - 0.1140 * u**4)
        )
        # Gentle a=0.8 mean-line camber (max ~0.011 chord for 2-series design Cl=0.2)
        yc = 0.011 * math.sin(math.pi * (u ** 0.85))
        # Engine frame: +X is forward, so leading edge is at 0 and trailing edge is at -chord
        x = -u * chord
        upper.append((x, (yc + yt) * chord))
        lower.append((x, (yc - yt) * chord))
    # Closed loop: TE -> upper -> LE -> lower -> TE (skip duplicate LE/TE)
    return list(reversed(upper)) + lower[1:-1]


def _wing_section_face(y_pos: float) -> bd.Face:
    """NACA 64_2A215 airfoil face at spanwise coordinate `y_pos` with 5 deg dihedral & 2 deg incidence."""
    chord = N["wing_chord_at_nacelle"].value
    tr = AFT["airfoil_thickness_ratio"].value
    dihedral_rad = math.radians(N["wing_dihedral_deg"].value)
    inc_rad = math.radians(N["wing_incidence_deg"].value)
    x_le = AFT["wing_le_x"].value
    # Left wing: +Y is outboard (rises with dihedral), -Y is inboard (drops with dihedral)
    z_le = AFT["wing_root_z"].value + y_pos * math.tan(dihedral_rad)

    cos_i = math.cos(inc_rad)
    sin_i = math.sin(inc_rad)
    pts_3d: list[bd.Vector] = []
    for lx, lz in _naca_64a215_coords(chord, tr, n_pts=26):
        # Positive wing incidence (+2 deg): leading edge up, trailing edge down (-X moves to -Z)
        rx = lx * cos_i + lz * sin_i
        rz = -lx * sin_i + lz * cos_i
        pts_3d.append(bd.Vector(x_le + rx, y_pos, z_le + rz))

    wire = bd.Wire.make_polygon(pts_3d + [pts_3d[0]])
    return bd.Face(wire)


@memo
def _build_wing_stub() -> bd.Solid:
    """Smooth NACA 64_2A215 left-wing stub spanning inboard and outboard of the nacelle."""
    y_in = -AFT["wing_stub_inboard_span"].value
    y_out = AFT["wing_stub_outboard_span"].value
    f_in = _wing_section_face(y_in)
    f_mid = _wing_section_face(0.0)
    f_out = _wing_section_face(y_out)
    return bd.loft([f_in, f_mid, f_out], ruled=True)


@memo
def _build_aft_nacelle_tailcone() -> bd.Solid:
    """Smooth superelliptical aft nacelle fairing tapering behind `FIREWALL_X = -840.0 mm`."""
    fw = H.COWL_STATIONS[0]
    x_fw = fw.x
    length = AFT["aft_nacelle_length"].value
    stations = [
        H.NacelleStation(x_fw, fw.half_width, fw.top_z, fw.bottom_z, fw.n_upper, fw.n_lower),
        H.NacelleStation(x_fw - length * 0.22, fw.half_width * 0.96, fw.top_z * 0.92, fw.bottom_z * 0.94, 2.55, 2.50),
        H.NacelleStation(x_fw - length * 0.50, fw.half_width * 0.80, fw.top_z * 0.68, fw.bottom_z * 0.72, 2.35, 2.30),
        H.NacelleStation(x_fw - length * 0.78, fw.half_width * 0.52, fw.top_z * 0.34, fw.bottom_z * 0.42, 2.15, 2.15),
        H.NacelleStation(x_fw - length, 68.0, 28.0, -72.0, 2.00, 2.00),
    ]
    faces = [H.cowl_section_face(st, inset=0.0, samples=36) for st in stations]
    return bd.loft(faces)


@memo
def _build_engine_bay_envelope() -> bd.Solid:
    """Outer envelope of the engine bay: the cowl's outside surface from the firewall to the nose.

    The wing stub is one lofted solid across the nacelle, so its leading edge (`wing_le_x`) lies ahead of the
    firewall, inside the bay. The bay is nacelle, not wing: the wing is cut by this envelope (issue #315)."""
    x_fw = H.FIREWALL_X
    x_nose = H.COWL_STATIONS[-1].x
    xs = [x_fw, -700.0, -580.0, -430.0, -280.0, -160.0, 0.0, x_nose]
    return bd.loft([H.cowl_section_face(H.interpolate_station(x), inset=0.0, samples=40) for x in xs])


@memo
def _build_wing_nacelle_fillets() -> list[bd.Solid]:
    """Smooth inboard and outboard wing-to-nacelle root fairing fillets."""
    x_fw = H.FIREWALL_X
    fw_hw = N["firewall_half_width"].value
    z_root = AFT["wing_root_z"].value
    fillets: list[bd.Solid] = []
    for side, tag in ((-1.0, "Inboard"), (1.0, "Outboard")):
        # Lofted streamlined fillet cuff straddling the nacelle-to-wing junction
        xs = [x_fw - 20.0, x_fw - 360.0, x_fw - 880.0, x_fw - 1340.0]
        rads = [42.0, 72.0, 58.0, 24.0]
        ys = [side * (fw_hw * f) for f in (0.98, 0.92, 0.72, 0.25)]
        faces = []
        for x, y, r in zip(xs, ys, rads):
            plane = bd.Plane((x, y, z_root), x_dir=_Y_AXIS, z_dir=_X_AXIS)
            faces.append(bd.Face(bd.Wire.make_circle(r, plane)))
        fillets.append(styled(bd.loft(faces), f"PA30_Wing_Nacelle_Fillet_{tag}", FILLET_GRAY))
    return fillets


@memo
def pa30_nacelle_context_components() -> list[bd.Shape]:
    """Return the aft nacelle tailcone, NACA 64_2A215 wing stub, and trimmed root fillets."""
    wing = _build_wing_stub()
    tailcone_full = _build_aft_nacelle_tailcone()
    # Keep wing stub, tailcone, and fillets strictly non-overlapping.
    wing_clean = wing - tailcone_full - _build_engine_bay_envelope()
    wing_solids = wing_clean.solids() if hasattr(wing_clean, "solids") else [wing_clean]
    # The firewall's flange, stiffeners and grommets stand on its aft face, inside the tailcone: the tailcone
    # carries a pocket for them (the tailcone is one solid, not a skin), so nothing of the firewall is in it.
    from powerplants.geometry import single_solid
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a.pa30_mount_firewall import pa30_firewall_components

    tailcone = single_solid(tailcone_full - bd.Compound(children=list(pa30_firewall_components())),
                            "PA-30 aft nacelle tailcone with the firewall pocket")
    out: list[bd.Shape] = [with_role(styled(tailcone, "PA30_Aft_Nacelle_Tailcone", AIRFRAME_WHITE), "nacelle")]
    for idx, ws in enumerate(sorted(wing_solids, key=lambda s: s.bounding_box().center().Y)):
        side = "Inboard" if ws.bounding_box().center().Y < 0 else "Outboard"
        out.append(styled(ws, f"PA30_NACA64_2A215_Wing_{side}_{idx + 1}", AIRFRAME_WHITE))

    # Trim each streamlined root fillet outside both tailcone and wing stub so zero overlaps occur
    for raw_fillet in _build_wing_nacelle_fillets():
        trimmed = raw_fillet - tailcone_full - wing
        sols = [s for s in (trimmed.solids() if hasattr(trimmed, "solids") else [trimmed]) if s.volume > 50.0]
        for s_idx, fs in enumerate(sols, start=1):
            suffix = "" if len(sols) == 1 else f"_{s_idx}"
            out.append(styled(fs, f"{raw_fillet.label}{suffix}", FILLET_GRAY))
    return with_role(out, "context")  # the wing and its fillets


@model
def build_pa30_nacelle_context() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-30 aft nacelle and NACA 64_2A215 wing stub."""
    return bd.Compound(label="PA30_Aft_Nacelle_Context", children=pa30_nacelle_context_components())


if __name__ == "__main__":
    build_pa30_nacelle_context()
