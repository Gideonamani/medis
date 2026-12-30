"""What the full-assembly checks of the carbureted O-540s ask alike: the joints and strokes of each cylinder, and which parts may stand in one another at rest."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor

from core.assembly_audit import GateResult, KinematicRule, PairContactRule

OVERLAP_MM3 = 1.0
CASE = r"^Crankcase__crankcase_half"
Meant = tuple[str, str, float, str]  # a part, the other, the most they share in mm3, why; each part is one regular expression


def kinematics(cylinders: dict) -> list[KinematicRule]:
    return [rule for n, c in cylinders.items() for rule in (
        KinematicRule(f"cylinder {n} piston in bore", rf"^Cylinder{n}__piston_(?!pin_plug|wrist)", c.x, c.bank_sign, 25.0, 110.0, 40.0),
        KinematicRule(f"cylinder {n} rod station", rf"^Cylinder{n}__conrod_", c.x, 0, 40.0, 0.0, 90.0),
    )]


def cylinder_contacts(cylinders: dict) -> list[PairContactRule]:
    return [rule for n in cylinders for rule in (
        PairContactRule(f"cylinder {n} <-> crankcase", rf"^Cylinder{n}__.*barrel", CASE, 1.0),
        PairContactRule(f"cylinder {n} <-> intake pipe", rf"^Cylinder{n}__intake_port_gasket", rf"^Induction__70485_Intake_Pipe_cyl_{n}$", 1.5),
        PairContactRule(f"cylinder {n} drain elbow <-> tube", rf"^Cylinder{n}__rocker_oil_drain_elbow", rf"^Drains__.*cyl_{n}", 1.5),
    )]


# Pairs meant to meet in every one of them.
MEANT: list[Meant] = [
    (r"__installed_base_seal", CASE, 520.0, "a cylinder's base seal, squeezed in the case's chamfer"),
    (r"^Cylinder\d__pushrod_\d$", r"__pushrod_socket_78524", 520.0, "the pushrod of a valve that is open at 0 degrees, before the clip poses it"),
    (r"^Valvetrain__78531_Oil_Pump_Body", r"^Valvetrain__74641", 60.0, "the oil pump's shaft in its bearing, as meshes"),
    (r"^AccessoryHousing__LW-25-.*_Bolt_Housing", CASE, 12.0, "the housing's bolts in the case's threads"),
    (r"__piston_ring_", r"__nitrided_barrel$", 20.0, "the piston rings on the bore, as meshes"),
    (r"__LW-13901_Induction_Plug$", r"__LW-13901_Oil_Sump$", 5.0, "the cap pressed into the hub at its own size, as meshes"),
    (r"__piston_wrist_pin$", r"__piston_forged_", 15.0, "the wrist pin in the piston, as meshes"),
    (r"__(intake|exhaust)_seat$", r"__cast_head_", 6.0, "the valve seats shrunk into the head"),
    (r"^Fuel__carburetor_venturi$", r"^Fuel__carburetor_throttle_body$", 4.0, "the venturi in the throttle body, as meshes"),
    (r"_canister_label_", r"_canister_label_", 40.0, "the print on the oil filter's label, one ink over another"),
]


def overlap_gate(meant: list[Meant], parts: list, _meshes: dict) -> GateResult:
    """Every part against every part whose box meets its own, on closed meshes: more than `OVERLAP_MM3` shared is a fault, unless `meant` lists the pair."""
    import numpy as np

    from scripts.check_o540_a4e5_case import as_arrays, mesh

    names = [p.label for p in parts]
    solids = [mesh(as_arrays(getattr(p, "solid", p).solids())) for p in parts]
    box = np.array([s.bounding_box() for s in solids])
    pairs = [(i, i + 1 + j) for i in range(len(solids))
             for j in np.where((box[i + 1:, :3] < box[i, 3:]).all(1) & (box[i + 1:, 3:] > box[i, :3]).all(1))[0]]
    with ThreadPoolExecutor(4) as pool:
        shared = list(pool.map(lambda ij: (solids[ij[0]] ^ solids[ij[1]]).volume(), pairs))
    failures, met = [], {}
    for (i, j), volume in zip(pairs, shared):
        if volume <= OVERLAP_MM3:
            continue
        rule = next((r for r in meant for a, b in ((names[i], names[j]), (names[j], names[i])) if re.search(r[0], a) and re.search(r[1], b)), None)
        if rule is None or volume > rule[2]:
            failures.append(f"{names[i]} stands in {names[j]} by {volume:.1f} mm3" + (f", more than the {rule[2]:g} of: {rule[3]}" if rule else ""))
        else:
            met[rule[3]] = max(met.get(rule[3], 0.0), round(volume, 1))
    unused = [r[3] for r in meant if r[3] not in met]
    failures += [f"no pair meets as expected any more, so drop the entry: {why}" for why in unused]
    return GateResult("Gate 4: overlaps at rest", not failures, f"{len(pairs)} pairs of {len(parts)} parts, {len(failures)} not meant", failures,
                      {"most_mm3_of_what_is_meant": met})
