"""Visual gallery models: core, valvetrain, mount, rod-sweep fix views and an 8-angle cranktrain rotation."""
import build123d as bd
from cad import model
from engines.lycoming_io320_b1a.assemblies.phase1_core import _build_core
from engines.lycoming_io320_b1a.subassemblies.camshaft import build_valvetrain
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from engines.lycoming_io320_b1a.subassemblies.crankcase import build_crankcase_half, build_crankcase_hardware
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder
from engines.lycoming_io320_b1a.subassemblies.dynafocal_mount import build_dynafocal_mount


@model
def g_valvetrain():
    return bd.Compound(label="valvetrain", children=[build_valvetrain(30.0), build_crankshaft(30.0)])


@model
def g_cranktrain():
    kids = [build_crankshaft(30.0), build_valvetrain(30.0)] + [build_piston_rod_at_cylinder(n, 30.0) for n in (1, 2, 3, 4)]
    return bd.Compound(label="cranktrain_and_valvetrain", children=kids)


@model
def g_core_open():
    return _build_core(include_right_case=False, crank_deg=30.0)


@model
def g_core_complete():
    return _build_core(include_right_case=True, crank_deg=30.0)


@model
def g_engine_on_mount():
    core = _build_core(include_right_case=True, crank_deg=30.0)
    return bd.Compound(label="engine_core_on_mount", children=[core, build_dynafocal_mount()])


@model
def g_left_half_bay():
    """Left case half + crank + rods at 90 deg (throws 1/2 down): shows the rod-sweep trough."""
    kids = [build_crankcase_half(+1), build_crankshaft(90.0)] + [build_piston_rod_at_cylinder(n, 90.0) for n in (1, 2, 3, 4)]
    return bd.Compound(label="left_half_rods_90", children=kids)



def _ct(deg):
    kids = [build_crankshaft(deg), build_valvetrain(deg)] + [build_piston_rod_at_cylinder(n, deg) for n in (1, 2, 3, 4)]
    return bd.Compound(label=f"cranktrain_{int(deg):03d}", children=kids)


@model
def r000(): return _ct(0.0)
@model
def r045(): return _ct(45.0)
@model
def r090(): return _ct(90.0)
@model
def r135(): return _ct(135.0)
@model
def r180(): return _ct(180.0)
@model
def r225(): return _ct(225.0)
@model
def r270(): return _ct(270.0)
@model
def r315(): return _ct(315.0)


if __name__ == "__main__":
    for f in (g_valvetrain, g_cranktrain, g_core_open, g_core_complete, g_engine_on_mount, g_left_half_bay,
              r000, r045, r090, r135, r180, r225, r270, r315):
        f()
