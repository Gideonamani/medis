"""The exploded clip of a bare engine or a firewall-forward installation, the same for every model.

Roles, templates and measured boxes give a plan (`core/explode_layout.py`); this module applies it to a GLB being
baked and writes the matching contract entries. Reassembly is the exploded clip played backwards by the viewer.
A new installation needs one line in `INSTALLATIONS`; a new engine needs none.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

from core import explode_layout as L
from core.explode_plan import Plan
from core.hardware_names import parse as parse_hardware
from core.legacy_part_roles import role_of
from core.part_roles import PartRole
from scripts.web_glb import qmul

ROOT = Path(__file__).resolve().parents[1]
KEYS_PER_MOVE = 12
KEYS_PER_TURN = 36   # a hinged part's own origin may stand a metre off the hinge: straight steps between keys stay under 1 mm
HIDE_SECONDS = 1.0   # context parts shrink away at the start of the clip
HIDDEN_SCALE = 0.001

# model id -> its folder in powerplants/. That folder, or a bare engine's in engines/, may hold an explode.json
# (what that model does differently, and why)
INSTALLATIONS = {
    "pa30-io320-b1a-left": "pa30_30_1231_left_lycoming_io320_b1a",
    "c172p-o320-d2j-installation": "c172p_17274010_lycoming_o320_d2j",
    "pa28-181-o360-a4m-installation": "pa28_181_28_8190001_lycoming_o360_a4m",
    "pa28-181-archer3-o360-a4m-installation": "pa28_181_28_8190001_lycoming_o360_a4m",  # same folder, variant="archer3"
    "pa24-250-o540-a1d5-installation": "pa24_250_24_3307_lycoming_o540_a1d5",
}


def exceptions_for(model: str) -> L.Exceptions:
    folder = INSTALLATIONS.get(model)
    home = ROOT / "powerplants" / folder if folder else ROOT / "engines" / model.replace("-", "_")
    path = home / "explode.json"
    return L.Exceptions.load(path if path.is_file() else None)


def part_role(model: str, name: str, box: L.Box, stated: Mapping[str, PartRole] | None,
              exceptions: L.Exceptions) -> PartRole:
    """The role of one part: the model's own exception, else what its builder stated (`core.part_roles.with_role`),
    else its catalogue slot (small hardware).

    `stated` is None when the parts come from a file that does not carry roles, such as a published GLB. Only then is
    the table of names asked, and it knows engine parts only."""
    if role := exceptions.role_for(name) or (stated or {}).get(name):
        return role
    if stated is not None and not parse_hardware(name):
        raise ValueError(f"part {name!r} states no role: give it one where it is built (core.part_roles.with_role)")
    return role_of(name, L.centre(box))


def take_roles(nodes: Iterable[dict]) -> dict[str, PartRole]:
    """Node name -> the role its builder stated, from the raw GLB of a bake (`web_finishes.export_raw_glb` with
    `part_roles`). Takes the roles off the nodes: they are the bake's, not the published file's."""
    return {node["name"]: PartRole.parse(role) for node in nodes if (role := node.get("extras", {}).pop("part_role", None))}


def layout_for(model: str, boxes_mm: Mapping[str, L.Box],
               stated: Mapping[str, PartRole] | None = None) -> tuple[L.Layout, L.Template]:
    """Lay out one model from its part names, boxes (CAD frame, mm) and stated roles. Any other model is laid out as a
    bare engine."""
    folder = INSTALLATIONS.get(model)
    template = L.load_template(installation="tractor_installation" if folder else None)
    exceptions = exceptions_for(model)
    parts = {name: (part_role(model, name, box, stated, exceptions), box) for name, box in boxes_mm.items()}
    return L.solve(parts, template, exceptions), template


def plan_for(model: str, boxes_mm: Mapping[str, L.Box], played_boxes_mm: Mapping[str, L.Box] | None = None,
             stated: Mapping[str, PartRole] | None = None) -> Plan:
    """The checked clip plan; raises when the layout has a problem, so a bad one cannot be baked.

    `played_boxes_mm`: the parts of the finished GLB. The plan then keeps this model's labels but takes every distance
    from the GLB, whose crank rests at another angle than the CAD, so that what is checked is what plays.
    """
    layout, template = layout_for(model, boxes_mm, stated)
    if played_boxes_mm is not None:
        played, _ = layout_for(model, played_boxes_mm, stated)
        if set(played.offsets) != set(layout.offsets):
            raise ValueError(f"{model}: groups differ from the GLB: {sorted(map(str, set(played.offsets) ^ set(layout.offsets)))}")
        layout.offsets = played.offsets
    if found := L.problems(layout):
        raise ValueError(f"{model}: " + "; ".join(found))
    plan = L.clip_plan(layout, template, exceptions_for(model))
    plan.hidden = sorted(layout.hidden)
    return plan


def exploded_channels(plan: Plan, nodes: Iterable[tuple[int, str, tuple[float, float, float]]],
                      to_gltf: Callable[[tuple[float, float, float]], tuple[float, float, float]],
                      rotations: Mapping[int, tuple[float, float, float, float]] | None = None,
                      turn_to_gltf: Callable[[tuple], tuple] | None = None) -> list[tuple]:
    """Animation channels for (node index, plan label, rest translation in CAD metres).

    A plan that opens parts on a hinge also needs the nodes' rest rotations (x, y, z, w; CAD frame) and how the GLB turns one."""
    nodes = list(nodes)
    missing = [label for _, label, _ in nodes if label not in plan.moves]
    if missing:
        raise ValueError(f"{len(missing)} parts have no entry in the explode plan, e.g. {missing[:5]}")
    out = []
    for index, label, rest in nodes:
        if label in plan.hidden:
            out.append((index, "scale", [0.0, HIDE_SECONDS, plan.duration], [1.0] * 3 + [HIDDEN_SCALE] * 6))
        moves, turn = plan.moves[label], plan.turns.get(label)
        if not moves and not turn:
            continue
        swing = [turn.t0 + (turn.t1 - turn.t0) * k / KEYS_PER_TURN for k in range(KEYS_PER_TURN + 1)] if turn else []
        times = sorted({0.0, plan.duration, *swing}
                       | {m.t0 + (m.t1 - m.t0) * k / KEYS_PER_MOVE for m in moves for k in range(KEYS_PER_MOVE + 1)})
        values: list[float] = []
        for t in times:
            d = plan.displacement(label, t)
            at = tuple(c / 1000.0 for c in turn.apply(tuple(1000.0 * c for c in rest), turn.deg_at(t))) if turn else rest
            values.extend(to_gltf(tuple(r + c / 1000.0 for r, c in zip(at, d))))
        if turn:
            if rotations is None or turn_to_gltf is None:
                raise ValueError(f"{label!r} opens on a hinge: this baker has to pass the nodes' rotations")
            when = sorted({0.0, *swing})
            out.append((index, "rotation", when, [c for t in when for c in turn_to_gltf(
                qmul(turn.quaternion(turn.deg_at(t)), rotations[index]))]))
        out.append((index, "translation", times, values))
    return out


def contract_motions(plan: Plan) -> list[dict]:
    """The exploded and reassembly entries of a 4212.animated-study/v1 contract."""
    stages = [{k: s[k] for k in ("id", "label", "start", "end")} for s in plan.stages]
    back = [{"id": "re-" + s["id"], "label": "Reinstall: " + s["label"],
             "start": round(1.0 - s["end"], 4), "end": round(1.0 - s["start"], 4)} for s in reversed(stages)]
    return [
        {"id": "exploded", "label": "Exploded overview", "loop": False, "loopable": False, "stages": stages},
        {"id": "reassembly", "label": "Reassembly overview", "clip": "exploded", "reverse": True,
         "loop": False, "loopable": False, "stages": back},
    ]


def video_story(title: str, plan: Plan) -> dict:
    """What `tools/story-render/render_story.mjs` needs to film the clip."""
    return {
        "title": title, "exploded_duration_s": plan.duration, "hidden": plan.hidden,
        "stages": [{"id": s["id"], "label": s["label"], "t0": s["start"] * plan.duration, "t1": s["end"] * plan.duration}
                   for s in plan.stages],
    }
