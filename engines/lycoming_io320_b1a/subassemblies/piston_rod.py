"""Lycoming IO-320-B1A Connecting Rod (78030-S) & High-Comp Piston (75089 / 14D23908).

Local unit orientation (before placement into cylinder station):
  - Big-end bearing bore centered at (0, 0, 0) with bore axis along X.
  - Rod shank extends along +Y (distance = conrod_length = 165.10 mm to wrist pin).
  - Piston crown faces +Y.

When placed into a cylinder station via `place_piston_rod(...)`, the big-end tracks
the exact crankpin (Y, Z) and the piston reciprocates strictly along the cylinder Y axis.
"""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.kinematics import solve_opposed_4cyl
from core.materials import Palette
from core.primitives import hex_head, label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.crankshaft import build_crankshaft

SYSTEM_TAG = "cranktrain"


@memo
def build_conrod_unit() -> bd.Compound:
    """Build one Lycoming 78030-S forged H-beam connecting rod with cap, shells, bushing & bolts."""
    L = S.conrod_length                     # 165.10 mm
    r_big_bore = S.conrod_big_end_bore / 2.0  # 29.048 mm
    r_pin_crank = S.crankpin_dia / 2.0      # 26.9875 mm
    r_big_od = r_big_bore + 8.5             # 37.55 mm
    w_big = S.conrod_big_end_width

    r_small_id = S.piston_pin_dia / 2.0     # 14.28 mm
    r_small_bush_od = r_small_id + 2.4      # 16.68 mm
    r_small_od = r_small_bush_od + 6.5      # 23.18 mm
    w_small = S.conrod_small_end_width      # 32.0 mm

    bolt_z = r_big_bore + 11.5              # 40.55 mm bolt center from axis

    # --- 1. Forged Connecting Rod Beam + Big-End Saddle + Small-End Eye ---
    with bd.BuildPart() as rod_bp:
        # Big-end housing ring (full ring split visually by bolt bosses)
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_big / 2.0)):
            bd.Circle(radius=r_big_od)
        bd.extrude(amount=w_big)

        # Big-end bolt bosses (upper & lower in Z, matching real 78030-S photo)
        for sz in (+1, -1):
            with bd.BuildSketch(bd.Plane.YZ.offset(-14.0)):
                with bd.Locations((0.0, sz * bolt_z)):
                    bd.RectangleRounded(34.0, 18.0, radius=4.0)
            bd.extrude(amount=28.0)

        # Small-end eye
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_small / 2.0)):
            with bd.Locations((L, 0.0)):
                bd.Circle(radius=r_small_od)
        bd.extrude(amount=w_small)

        # Tapered H-beam shank outer envelope (between big-end and small-end)
        with bd.BuildSketch(bd.Plane.YZ.offset(-12.5)):
            pts = [
                (r_big_od - 6.0, +16.5),
                (L - r_small_od + 5.0, +11.5),
                (L - r_small_od + 5.0, -11.5),
                (r_big_od - 6.0, -16.5),
            ]
            bd.Polygon(*pts)
        bd.extrude(amount=25.0)

        # H-beam side lightening pockets on +X and -X faces
        for sx in (+1, -1):
            x_plane = 4.2 if sx > 0 else -13.5
            with bd.BuildSketch(bd.Plane.YZ.offset(x_plane)):
                ppts = [
                    (r_big_od + 8.0, +10.5),
                    (L - r_small_od - 7.0, +6.5),
                    (L - r_small_od - 7.0, -6.5),
                    (r_big_od + 8.0, -10.5),
                ]
                bd.Polygon(*ppts)
                bd.fillet(bd.vertices(), radius=3.0)
            bd.extrude(amount=9.3, mode=bd.Mode.SUBTRACT)

        # Big-end bearing bore
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_big / 2.0 - 2.0)):
            bd.Circle(radius=r_big_bore)
        bd.extrude(amount=w_big + 4.0, mode=bd.Mode.SUBTRACT)

        # Small-end bushing bore
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_small / 2.0 - 2.0)):
            with bd.Locations((L, 0.0)):
                bd.Circle(radius=r_small_bush_od)
        bd.extrude(amount=w_small + 4.0, mode=bd.Mode.SUBTRACT)

    rod_solid = label_shape(rod_bp.part, "conrod_forging_78030", Palette.FORGED_STEEL)

    # --- 2. Split Tri-Metal Big-End Bearing Shell ---
    with bd.BuildPart() as shell_bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(-(w_big - 2.0) / 2.0)):
            bd.Circle(radius=r_big_bore)
            bd.Circle(radius=r_pin_crank + 0.05, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=w_big - 2.0)
    shell_solid = label_shape(shell_bp.part, "conrod_bearing_shell", Palette.BEARING_SHELL)

    # --- 3. Bronze Small-End Piston Pin Bushing (LW-13923) ---
    with bd.BuildPart() as bush_bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_small / 2.0)):
            with bd.Locations((L, 0.0)):
                bd.Circle(radius=r_small_bush_od)
                bd.Circle(radius=r_small_id + 0.03, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=w_small)
    bush_solid = label_shape(bush_bp.part, "conrod_small_end_bushing_LW13923", Palette.BEARING_BRONZE)

    # --- 4. Two 3/8-24 Connecting Rod Bolts & Copper-Bronze Nuts (74646 / LW-12186) ---
    children: list[bd.Shape] = [rod_solid, shell_solid, bush_solid]
    for idx, sz in enumerate((+1, -1), 1):
        # Bolt shank along Y across split line
        with bd.BuildPart() as bolt_bp:
            with bd.Locations((0.0, 0.0, sz * bolt_z)):
                bd.Cylinder(radius=S.conrod_bolt_dia / 2.0, height=56.0, rotation=(90, 0, 0))
            # Bolt head on rod side (+Y)
            head = hex_head(across_flats=14.3, height=7.5, chamfer_top=1.0)
            bd.add(head.rotate(bd.Axis.X, -90.0).moved(bd.Location((0.0, 17.5, sz * bolt_z))))
        children.append(label_shape(bolt_bp.part, f"conrod_bolt_{idx}", Palette.FASTENER_BLACK))

        # Copper-tinted nut on cap side (-Y) — iconic visual detail from real 78030-S photo!
        nut = hex_head(across_flats=14.3, height=9.5, chamfer_top=1.2)
        nut = nut.rotate(bd.Axis.X, 90.0).moved(bd.Location((0.0, -17.5, sz * bolt_z)))
        children.append(label_shape(nut, f"conrod_nut_{idx}_74646", Palette.COPPER_GASKET))

    return bd.Compound(label="conrod_assembly_78030", children=children)


@memo
def build_piston_unit() -> bd.Compound:
    """Build one Lycoming 8.5:1 forged piston (75089/14D23908) + 3 rings + wrist pin + plugs.

    Centered on wrist pin axis at (0, 0, 0), crown facing +Y (`piston_compression_height`).
    """
    r_skirt = S.piston_od_skirt / 2.0       # 64.884 mm
    r_crown = S.piston_od_crown / 2.0       # 64.503 mm
    h_comp = S.piston_compression_height    # 43.0 mm (pin center -> crown)
    h_skirt = S.piston_height - h_comp      # 39.0 mm (pin center -> skirt bottom)
    r_pin_bore = S.piston_pin_bore / 2.0    # 14.289 mm
    r_pin_od = S.piston_pin_dia / 2.0       # 14.280 mm
    r_pin_id = S.piston_pin_id / 2.0        # 7.188 mm

    # Ring groove Y positions relative to wrist pin (Y=0)
    groove_ys = [h_comp - 9.0, h_comp - 16.0, h_comp - 24.0]
    groove_hs = [2.4, 2.4, 4.8]             # 2 compression rings + 1 wider oil control ring
    groove_depth = 5.4

    with bd.BuildPart() as pist_bp:
        # Outer revolved profile: slight taper from skirt to crown land + flat high-comp crown
        # Built along +Y axis by constructing along +Z then rotating -90 deg about X
        with bd.BuildSketch(bd.Plane.XZ):
            pts = [
                (0.0, h_comp),
                (r_crown - 1.5, h_comp),
                (r_crown, h_comp - 1.5),
                (r_crown, h_comp - 28.0),
                (r_skirt, -h_skirt),
                (r_skirt - 7.5, -h_skirt),
                (r_skirt - 9.5, h_comp - 14.0),
                (0.0, h_comp - 12.0),
            ]
            bd.Polygon(*pts)
        # Revolve about Z then rotate so +Z maps to +Y
        bd.revolve(axis=bd.Axis.Z)

    piston_body = pist_bp.part.rotate(bd.Axis.X, -90.0)

    # Subtract ring grooves, internal pin bosses, side wrist-pin relief pockets, valve reliefs & pin bore
    with bd.BuildPart() as pmod:
        bd.add(piston_body)

        # Add solid wrist-pin bosses inside the skirt so the pin bore has full bearing length
        with bd.BuildSketch(bd.Plane.YZ.offset(-54.0)):
            bd.Circle(radius=21.0)
        bd.extrude(amount=108.0)

        # Trim interior bosses to stay inside outer skirt envelope
        with bd.BuildSketch(bd.Plane.XZ.offset(-h_skirt)):
            bd.Circle(radius=r_skirt + 40.0)
            bd.Circle(radius=r_skirt, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=S.piston_height + 2.0, mode=bd.Mode.SUBTRACT)

        # Clear central cavity for connecting rod small-end strictly BELOW crown underside (Y in [-45, +24])
        # Note: on Plane.YZ, local X = world Y, local Y = world Z
        with bd.BuildSketch(bd.Plane.YZ.offset(-19.5)):
            with bd.Locations((-10.5, 0.0)):
                bd.Rectangle(69.0, 96.0)
        bd.extrude(amount=39.0, mode=bd.Mode.SUBTRACT)

        # Cut 3 circumferential piston ring grooves
        for gy, gh in zip(groove_ys, groove_hs):
            with bd.BuildSketch(bd.Plane.XZ.offset(-(gy + gh / 2.0))):
                bd.Circle(radius=r_skirt + 2.0)
                bd.Circle(radius=r_crown - groove_depth, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=gh, mode=bd.Mode.SUBTRACT)

        # Cut 2 circular valve relief pockets on the piston crown (from real 14D23908 photo!)
        for sz in (+1, -1):
            with bd.BuildSketch(bd.Plane.XZ.offset(-(h_comp - 3.2))):
                with bd.Locations((0.0, sz * 26.0)):
                    bd.Circle(radius=25.0)
            bd.extrude(amount=5.0, mode=bd.Mode.SUBTRACT)

        # Cut recessed side wrist-pin pockets on +X and -X skirt sides strictly below oil ring groove
        for sx in (+1, -1):
            x_off = 48.0 if sx > 0 else -74.0
            with bd.BuildSketch(bd.Plane.YZ.offset(x_off)):
                with bd.Locations((-14.0, 0.0)):
                    bd.RectangleRounded(52.0, 68.0, radius=12.0)
            bd.extrude(amount=26.0, mode=bd.Mode.SUBTRACT)

        # Cut through wrist-pin bore along X
        with bd.BuildSketch(bd.Plane.YZ.offset(-70.0)):
            bd.Circle(radius=r_pin_bore)
        bd.extrude(amount=140.0, mode=bd.Mode.SUBTRACT)

    piston_solid = label_shape(pmod.part, "piston_forged_75089", Palette.PISTON_ALUMINUM)
    children: list[bd.Shape] = [piston_solid]

    # --- 3 Piston Rings ---
    for idx, (gy, gh) in enumerate(zip(groove_ys, groove_hs), 1):
        with bd.BuildPart() as ring_bp:
            with bd.BuildSketch(bd.Plane.XZ.offset(-(gy + (gh - 0.3) / 2.0))):
                bd.Circle(radius=r_skirt + 0.35)
                bd.Circle(radius=r_crown - groove_depth + 0.6, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=gh - 0.3)
        children.append(label_shape(ring_bp.part, f"piston_ring_{idx}", Palette.PISTON_RING))

    # --- Hollow Steel Wrist Pin (Ø28.56 OD × Ø14.38 ID × 92 mm long) ---
    pin_len = 92.0
    with bd.BuildPart() as pin_bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(-pin_len / 2.0)):
            bd.Circle(radius=r_pin_od)
            bd.Circle(radius=r_pin_id, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=pin_len)
    children.append(label_shape(pin_bp.part, "piston_wrist_pin", Palette.MACHINED_STEEL))

    # --- Two Aluminum Wrist Pin End Plugs (LW-11775) ---
    for idx, sx in enumerate((+1, -1), 1):
        with bd.BuildPart() as plug_bp:
            # Outer mushroom cap + inner shank
            x_base = sx * (pin_len / 2.0)
            if sx > 0:
                with bd.BuildSketch(bd.Plane.YZ.offset(x_base - 8.0)):
                    bd.Circle(radius=r_pin_id - 0.05)
                bd.extrude(amount=8.0)
                with bd.BuildSketch(bd.Plane.YZ.offset(x_base)):
                    bd.Circle(radius=r_pin_od - 0.1)
                bd.extrude(amount=6.0)
            else:
                with bd.BuildSketch(bd.Plane.YZ.offset(x_base)):
                    bd.Circle(radius=r_pin_id - 0.05)
                bd.extrude(amount=8.0)
                with bd.BuildSketch(bd.Plane.YZ.offset(x_base - 6.0)):
                    bd.Circle(radius=r_pin_od - 0.1)
                bd.extrude(amount=6.0)
        children.append(label_shape(plug_bp.part, f"piston_pin_plug_{idx}", Palette.CAST_ALUMINUM))

    return bd.Compound(label="piston_assembly_75089", children=children)


def build_piston_rod_at_cylinder(
    cyl_number: int,
    global_crank_deg: float = 0.0,
) -> bd.Compound:
    """Place connecting rod + piston for `cyl_number` at exact 4-stroke crank angle."""
    st = I.CYLINDERS[cyl_number]
    kin = solve_opposed_4cyl(
        global_crank_deg=global_crank_deg,
        crank_radius_mm=S.crank_radius,
        rod_length_mm=S.conrod_length,
    )[cyl_number]

    # Exact crankpin coordinates at `global_crank_deg` (CW viewed from rear = +X rot)
    # At global_crank_deg = 0: crankpin is at st.crankpin_vec_yz = (py0, pz0)
    py0, pz0 = st.crankpin_vec_yz
    ang_rot = math.radians(I.CRANK_ROTATION_SIGN * global_crank_deg)
    pin_y = py0 * math.cos(ang_rot) - pz0 * math.sin(ang_rot)
    pin_z = py0 * math.sin(ang_rot) + pz0 * math.cos(ang_rot)

    # Wrist pin sits strictly on the cylinder bank axis (Z = 0, Y = bank_sign * dist)
    # Compute exact wrist_y from crankpin (pin_y, pin_z) and rod length L:
    dz = -pin_z
    dy_mag = math.sqrt(max(S.conrod_length**2 - dz**2, 1.0))
    wrist_y = pin_y + st.bank_sign * dy_mag
    wrist_z = 0.0

    # Rod angle in YZ plane from crankpin -> wrist pin (local rod points along +Y)
    rod_angle_deg = math.degrees(math.atan2(wrist_z - pin_z, wrist_y - pin_y))

    rod = build_conrod_unit().rotate(bd.Axis.X, rod_angle_deg).moved(
        bd.Location((st.x, pin_y, pin_z))
    )
    rod.label = f"cyl{cyl_number}_conrod"

    # Piston crown faces +Y for left bank (+1) and -Y for right bank (-1)
    piston = build_piston_unit()
    if st.bank_sign < 0:
        piston = piston.rotate(bd.Axis.X, 180.0)
    piston = piston.moved(bd.Location((st.x, wrist_y, wrist_z)))
    piston.label = f"cyl{cyl_number}_piston"

    return bd.Compound(label=f"cyl{cyl_number}_piston_rod", children=[rod, piston])


@model
def piston_rod_unit():
    """Single Connecting Rod + Piston Assembly (for detailed inspection)."""
    rod = build_conrod_unit()
    piston = build_piston_unit().moved(bd.Location((0.0, S.conrod_length, 0.0)))
    return bd.Compound(label="io320_b1a_piston_rod_unit", children=[rod, piston])


@model
def cranktrain():
    """Complete IO-320-B1A Cranktrain (Crankshaft + all 4 Pistons & Rods at 30 deg)."""
    crank_deg = 30.0
    children: list[bd.Shape] = [build_crankshaft(crank_deg)]
    for cyl_no in (1, 2, 3, 4):
        children.append(build_piston_rod_at_cylinder(cyl_no, crank_deg))
    return bd.Compound(label="io320_b1a_cranktrain", children=children)


if __name__ == "__main__":
    piston_rod_unit()
    cranktrain()
