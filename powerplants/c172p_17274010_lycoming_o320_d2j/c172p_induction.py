"""Reproduce the archived C172P induction placement study."""

import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_induction_datums as I
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_carb_airbox import build_airbox
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_heat_shroud import build_shroud
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_filter import build_filter
from powerplants.firewall_forward import _c172_heat_frames
from powerplants.geometry import sweep
from powerplants.layouts import point

SYSTEM_TAG = "induction_fuel"
EXPLODE_VECTOR = (82, 0, 0)


def installation_poses():
    from engines.lycoming_o320_d2j.engine import carb_inlet
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_housing_datums import filter_pose

    center, axis, outward, _ = _c172_heat_frames()
    airbox = bd.Pos(*I.ARCHIVED_CARB_MATE)
    carb_pt, _ = carb_inlet()
    return {
        "airbox": airbox,
        # The deep 0552163-14 pan is shaped around the installed muffler and cowl, so the
        # filter keeps its installed place relative to the airbox here too.
        "filter": airbox * bd.Pos(*carb_pt).inverse() * filter_pose(),
        "shroud": bd.Plane(center, x_dir=axis, z_dir=outward).location,
    }


def _world_port(pose, port):
    origin, direction, diameter = port
    start = point(pose, origin)
    return start, (point(pose, origin + direction) - start).normalized(), diameter


def installation_ports():
    poses = installation_poses()
    ports = {key: _world_port(poses["airbox"], value) for key, value in I.airbox_ports().items()}
    ports["filter"] = _world_port(poses["filter"], I.filter_outlet())
    ports["shroud"] = _world_port(poses["shroud"], I.shroud_outlet())
    return ports


def _hose_path(source, destination, source_lead, destination_lead):
    start, s_dir, _ = source
    end, e_dir, _ = destination
    run = end - start
    if (s_dir + e_dir).length < 1e-6 and s_dir.cross(run).length < 1e-6:
        # A short straight boot, as from the deep pan's round outlet to the airbox collar.
        return bd.Edge.make_line(start + s_dir * .10, end + e_dir * .10)
    return bd.Edge.make_bezier(start + s_dir * .10, start + s_dir * source_lead,
                               end + e_dir * destination_lead, end + e_dir * .10)


@memo
def build_ducts():
    ports = installation_ports()
    groups = {}
    for kind, upstream, downstream, leads, part_name, color in (
        ("cold", "filter", "cold", (8, 8), "S2282-2_cold_air_hose_study", "#313940"),
        ("heat", "shroud", "heat", (105, 170), "S1053K20T_flexible_carb_heat_duct", "#a65336"),
    ):
        source, destination = ports[upstream], ports[downstream]
        bore = source[2]
        assert bore == destination[2]
        wall = 2
        outside = bore + 2 * wall
        path = _hose_path(source, destination, *leads)
        hose = sweep(part_name, path, outside, wall, color)
        clamps = []
        a, b = 2 / path.length, 11 / path.length
        for key, fraction in ((upstream, (a, b)), (downstream, (1 - b, 1 - a))):
            band = sweep(f"S1891-48_{kind}_duct_band_{key}", path.trim(*fraction),
                         outside + 1.8, .8, Palette.MACHINED_STEEL)
            clamps.append(band)
        groups[kind] = [hose, *clamps]
    return groups


def build_induction(angle=None):
    """Build both duct routes on the archived aircraft and carburetor frames."""
    poses = installation_poses()
    ducts = build_ducts()
    parts = [
        *[poses["airbox"] * item for item in build_airbox(angle).children],
        *[poses["filter"] * item for item in build_filter().children],
        *[poses["shroud"] * item for item in build_shroud().children],
        *ducts["cold"],
        *ducts["heat"],
    ]
    return bd.Compound(label="Cessna 172P 17274010 induction placement study", children=parts)


@model
def c172p_induction_installation():
    return build_induction()


def build_heat_delivery():
    pose = installation_poses()["shroud"]
    shroud = [pose * item for item in build_shroud().children]
    return bd.Compound(label="Cessna 172P No. 3 carb-heat delivery",
                       children=[*shroud, *build_ducts()["heat"]])


@model
def c172p_no3_heat_delivery():
    return build_heat_delivery()


if __name__ == "__main__":
    c172p_induction_installation()
    c172p_no3_heat_delivery()
