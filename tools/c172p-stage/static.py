"""Rebuild the reviewed geometry using the full-assembly audit's source-checked cache."""
import build123d as bd
from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
from scripts.geometry_cache import cached_list
from scripts.check_memo import run_memo
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

with run_memo():
    parts = []
    for name, build, args in standalone_groups(include_crankcase_hardware=False, crank_deg=30.0):
        parts.extend(cached_list(f"o320_d2j_standalone__{name}", build, *args, as_stored=True))
    solids = [lp.solid for lp in installation_parts(engine_parts=parts, livery=True)]
    assert len({s.label for s in solids}) == len(solids) == 1033
    assert all(s.is_valid and s.volume > 0 for s in solids)
    assert bd.export_gltf(bd.Compound(label="C172P_Full_Cowling_On", children=solids),
                          'build/preview/source.glb', binary=True, linear_deflection=0.35, angular_deflection=0.25)
