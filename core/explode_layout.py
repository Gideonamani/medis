"""Exploded layout from part roles: an authored template says where, the geometry says how far.

A template (`core/explode_templates/*.json`) puts each role in a lane (forward, aft, up, down, outboard), in order from
the anchor outwards, and in a stage. The solver only stacks: each rank of a lane starts one gap past the rank inside
it, measured on the parts' boxes. There is no search and no per-model code. An installation template wraps an engine
template: its lanes go outside the engine's, its stages come before.

A model that truly differs has an `explode.json` beside it (`medis.explode-exceptions/v1`); every entry gives a reason.

Units are millimetres in the CAD frame (+X forward, +Y left, +Z up). Standard library only.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

from core.explode_plan import Move, Plan, Turn
from core.part_roles import ROLES, PartRole

Vec = tuple[float, float, float]
Box = tuple[float, float, float, float, float, float]  # x0, y0, z0, x1, y1, z1

TEMPLATES = Path(__file__).with_name("explode_templates")
TEMPLATE_SCHEMA = "medis.explode-template/v1"
EXCEPTIONS_SCHEMA = "medis.explode-exceptions/v1"
DIRECTIONS: dict[str, Vec] = {"forward": (1, 0, 0), "aft": (-1, 0, 0), "up": (0, 0, 1), "down": (0, 0, -1),
                              "left": (0, 1, 0), "right": (0, -1, 0)}
LANES = ("forward", "aft", "up", "down", "outboard")
OVERLAP_MM = 5.0   # group boxes may touch by this much before a pair is reported
STAGE_RATIO = 2.5  # the longest stage may take this many times the shortest


def union(boxes) -> Box:
    boxes = list(boxes)
    return tuple([min(b[i] for b in boxes) for i in range(3)] + [max(b[i] for b in boxes) for i in range(3, 6)])


def shifted(b: Box, v: Vec) -> Box:
    return (b[0] + v[0], b[1] + v[1], b[2] + v[2], b[3] + v[0], b[4] + v[1], b[5] + v[2])


def turned(b: Box, turn: Turn) -> Box:
    """A box round `b` after the whole turn."""
    corners = [turn.apply((x, y, z), turn.deg) for x in (b[0], b[3]) for y in (b[1], b[4]) for z in (b[2], b[5])]
    return tuple([min(c[i] for c in corners) for i in range(3)] + [max(c[i] for c in corners) for i in range(3)])


def centre(b: Box) -> Vec:
    return ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2)


def _span(b: Box, d: Vec) -> tuple[float, float]:
    """Extent of a box along an axis direction."""
    i = next(k for k in range(3) if d[k])
    return (b[i], b[i + 3]) if d[i] > 0 else (-b[i + 3], -b[i])


def _depth(a: Box, b: Box) -> float:
    """How far two boxes run into each other (mm); negative when they are apart."""
    return min(min(a[k + 3], b[k + 3]) - max(a[k], b[k]) for k in range(3))


# -------------------------------------------------------------------------------------------------- template
@dataclass(frozen=True)
class Rank:
    roles: tuple[str, ...]
    gap: float
    lead: dict[str, dict[str, float]] = field(default_factory=dict, hash=False)  # role or role:unit -> direction -> mm


@dataclass(frozen=True)
class Stage:
    id: str
    label: str
    roles: tuple[str, ...]


@dataclass(frozen=True)
class Template:
    anchor: frozenset[str]
    hidden: frozenset[str]
    lanes: dict[str, tuple[Rank, ...]]
    stages: tuple[Stage, ...]

    @property
    def placed(self) -> set[str]:
        return {r for ranks in self.lanes.values() for rank in ranks for r in rank.roles} | self.anchor | self.hidden


def load_template(engine: str = "opposed_engine", installation: str | None = None) -> Template:
    """The engine template, wrapped by an installation template when one is named.

    A rank's `alone_gap_mm` replaces its `gap_mm` when no installation wraps the engine: a bare engine has room to open wider.
    """
    docs = [json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8"))
            for name in (engine, installation) if name]
    for doc in docs:
        if doc.get("schema") != TEMPLATE_SCHEMA:
            raise ValueError(f"{doc.get('id')}: not a {TEMPLATE_SCHEMA} template")
    lanes = {lane: tuple(Rank(tuple(r["roles"]), float(r["gap_mm"] if installation else r.get("alone_gap_mm", r["gap_mm"])), r.get("lead_mm", {})) for d in docs for r in d["lanes"].get(lane, ()))
             for lane in LANES}
    # an installation may take a role of the engine off earlier, in one of its own stages
    early = {r for d in docs[1:] for s in d["stages"] for r in s["roles"]}
    stages = tuple(Stage(s["id"], s["label"], tuple(r for r in s["roles"] if d is not docs[0] or r not in early))
                   for d in reversed(docs) for s in d["stages"])
    t = Template(frozenset(r for d in docs for r in d.get("anchor", ())),
                 frozenset(r for d in docs for r in d.get("hidden", ())), lanes, stages)
    in_lanes = [r for ranks in lanes.values() for rank in ranks for r in rank.roles]
    in_stages = [r for s in stages for r in s.roles]
    unknown = (set(in_lanes) | set(in_stages) | t.anchor | t.hidden) - set(ROLES)
    extra = {k for d in docs for k in d["lanes"]} - set(LANES)
    if unknown or extra:
        raise ValueError(f"template names unknown roles {sorted(unknown)} or lanes {sorted(extra)}")
    for rank in (rank for ranks in lanes.values() for rank in ranks):
        if {k.split(":")[0] for k in rank.lead} - set(rank.roles) or {k for v in rank.lead.values() for k in v} - set(LANES):
            raise ValueError(f"lead_mm of {rank.roles} names another role or an unknown direction")
    if len(set(in_lanes)) != len(in_lanes) or sorted(in_lanes) != sorted(in_stages):
        raise ValueError("every moving role needs exactly one lane and one stage; check "
                         f"{sorted(set(in_lanes) ^ set(in_stages)) or 'duplicates'}")
    if not t.anchor or t.anchor & set(in_lanes):
        raise ValueError("a template needs an anchor role that no lane moves")
    return t


@dataclass(frozen=True)
class Exceptions:
    """What one model does differently, each with its reason.

    `keep_together`: roles (or role:unit) that leave as one group. `leaves_before`: a role:unit that has to go before
    a role of an earlier stage, which it would trap. `accepted`: contacts of rigid parts on the way out that no simple
    path avoids, as (name pattern, name pattern, largest overlap in mm3, reason); the path check still measures them.
    `lead`: a role (or role:unit) that steps aside another way than the template says; a list of moves is made one after another.
    `roles`: parts, by name pattern, that are something else on this model than their name says.
    `opening`: a first stage of its own, in which roles (or role:unit) turn on their hinges and stay open; they leave as
    they stand then. `apart`: how far a role (or role:unit) ends from where its lane puts it, so that a nut can float off its bolt. `labels`: another name for a stage of the template, by its id, where this model shows something else in it.
    A file may extend another one (`extends`, a path relative to it): an aircraft its engine, a variant its sister.
    """

    keep_together: tuple[tuple[str, tuple[str, ...], str], ...] = ()
    accepted: tuple[tuple[str, str, float, str], ...] = ()
    lead: Mapping[str, Mapping[str, float] | Sequence[Mapping[str, float]]] = field(default_factory=dict)
    leaves_before: Mapping[str, str] = field(default_factory=dict)
    roles: tuple[tuple[str, PartRole], ...] = ()
    opening: Stage | None = None
    turns: Mapping[str, Turn] = field(default_factory=dict)
    labels: Mapping[str, str] = field(default_factory=dict)
    apart: Mapping[str, Mapping[str, float]] = field(default_factory=dict)

    def turn_of(self, role: PartRole) -> Turn | None:
        return self.turns.get(str(role), self.turns.get(role.role))

    def role_for(self, name: str) -> PartRole | None:
        return next((role for pattern, role in self.roles if re.match(pattern, name)), None)

    def accepts(self, a: str, b: str, mm3: float) -> bool:
        return any(mm3 <= cap and ((re.match(x, a) and re.match(y, b)) or (re.match(x, b) and re.match(y, a)))
                   for x, y, cap, _ in self.accepted)

    @classmethod
    def load(cls, path: Path | None) -> "Exceptions":
        if path is None:
            return cls()
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        if doc.get("schema") != EXCEPTIONS_SCHEMA or set(doc) - {"schema", "keep_together", "accepted", "lead_mm", "leaves_before", "roles", "extends", "opening", "labels", "apart_mm"}:
            raise ValueError(f"{path}: not a {EXCEPTIONS_SCHEMA} file")
        base = cls.load(Path(path).parent / doc["extends"]) if "extends" in doc else cls()
        rows = []
        for e in doc.get("keep_together", ()):
            if not str(e.get("reason", "")).strip():
                raise ValueError(f"{path}: an exception needs a reason")
            unknown = {r.split(":")[0] for r in (e["as"], *e["roles"])} - set(ROLES)
            if unknown:
                raise ValueError(f"{path}: unknown roles {sorted(unknown)}")
            rows.append((e["as"], tuple(e["roles"]), e["reason"]))
        accepted = [(e["a"], e["b"], float(e["max_mm3"]), str(e.get("reason", "")).strip()) for e in doc.get("accepted", ())]
        if not all(e[3] for e in accepted):
            raise ValueError(f"{path}: an accepted contact needs a reason")
        lead = {e["role"]: e["move"] for e in doc.get("lead_mm", ()) if str(e.get("reason", "")).strip()}
        if len(lead) != len(doc.get("lead_mm", ())) or {k.split(":")[0] for k in lead} - set(ROLES) or {
                d for v in lead.values() for move in _moves(v) for d in move} - {*LANES, *DIRECTIONS}:
            raise ValueError(f"{path}: a lead_mm needs a known role, known directions and a reason")
        before = {e["unit"]: e["before"] for e in doc.get("leaves_before", ()) if str(e.get("reason", "")).strip()}
        if len(before) != len(doc.get("leaves_before", ())) or {
                r.split(":")[0] for r in (*before, *before.values())} - set(ROLES) or any(":" not in u for u in before):
            raise ValueError(f"{path}: a leaves_before needs a role:unit, a known role and a reason")
        if not all(str(e.get("reason", "")).strip() for e in doc.get("roles", ())):
            raise ValueError(f"{path}: a role needs a reason")
        roles = tuple((e["parts"], PartRole(*e["role"].split(":"))) for e in doc.get("roles", ()))
        apart = {e["role"]: e["move"] for e in doc.get("apart_mm", ()) if str(e.get("reason", "")).strip()}
        if len(apart) != len(doc.get("apart_mm", ())) or {u.split(":")[0] for u in apart} - set(ROLES):
            raise ValueError(f"{path}: an apart_mm needs a known role and a reason")
        opening, turns = base.opening, base.turns
        if o := doc.get("opening"):
            if not all(str(e.get("reason", "")).strip() for e in o["turns"]) or {e["role"].split(":")[0] for e in o["turns"]} - set(ROLES):
                raise ValueError(f"{path}: a turn needs a known role and a reason")
            turns = {e["role"]: Turn(tuple(e["from"]), tuple(e["to"]), float(e["deg"])) for e in o["turns"]}
            opening = Stage(o["id"], o["label"], tuple(turns))
        return cls((*rows, *base.keep_together), (*accepted, *base.accepted), {**base.lead, **lead},
                   {**base.leaves_before, **before}, (*roles, *base.roles), opening, turns, {**base.labels, **doc.get("labels", {})},
                   {**base.apart, **apart})

    def apply(self, role: PartRole) -> PartRole:
        for target, roles, _ in self.keep_together:
            if role.role in roles or str(role) in roles:
                return PartRole(*target.split(":"))
        return role


# ---------------------------------------------------------------------------------------------------- layout
@dataclass
class Layout:
    members: dict[PartRole, list[str]]
    rest: dict[PartRole, Box]
    offsets: dict[PartRole, Vec]
    hidden: list[str]
    stages: list[dict]
    anchor: frozenset[str]
    lane: dict[PartRole, str] = field(default_factory=dict)
    turns: dict[PartRole, Turn] = field(default_factory=dict)  # groups that stand open on a hinge; `rest` is how they stand then

    def final(self, g: PartRole) -> Box:
        return shifted(self.rest[g], self.offsets[g])

    def part_offsets(self) -> dict[str, Vec]:
        return {p: self.offsets[g] for g, parts in self.members.items() for p in parts}


def solve(parts: Mapping[str, tuple[PartRole, Box]], template: Template, exceptions: Exceptions = Exceptions()) -> Layout:
    """Place every group. `parts` maps a part's name to its role and its box in the assembled pose (mm)."""
    members: dict[PartRole, list[str]] = {}
    hidden: list[str] = []
    for name, (role, _) in parts.items():
        if role.role in template.hidden:
            hidden.append(name)
        else:
            members.setdefault(exceptions.apply(role), []).append(name)
    lost = sorted({g.role for g in members} - template.placed)
    if lost:
        raise ValueError(f"the template does not place these roles: {lost}")
    if not any(g.role in template.anchor for g in members):
        raise ValueError(f"no part has the anchor role {sorted(template.anchor)}")
    turns = {g: turn for g in members if (turn := exceptions.turn_of(g))}
    if len(turns) < len(exceptions.turns):
        raise ValueError(f"explode.json opens parts this model does not have: {sorted(exceptions.turns)}")
    rest = {g: union(turned(parts[p][1], turns[g]) if g in turns else parts[p][1] for p in names) for g, names in members.items()}
    core = union(rest[g] for g in members if g.role in template.anchor)
    out = Layout(members, rest, {g: (0.0, 0.0, 0.0) for g in members}, hidden, [], template.anchor, turns=turns)

    for lane, ranks in template.lanes.items():
        sides = ("left", "right") if lane == "outboard" else (lane,)
        edge, travel = max(_span(core, DIRECTIONS[s])[1] for s in sides), 0.0
        for rank in ranks:
            groups = [(g, side) for g in sorted(members) if g.role in rank.roles
                      for side in [("left" if centre(rest[g])[1] >= 0 else "right") if lane == "outboard" else lane]]
            if not groups:
                continue
            # The whole rank moves by one distance (both banks alike), so a rank keeps its alignment. It always goes
            # at least a gap further than the rank inside it, so nothing stays behind or is caught up.
            dist = max(travel + rank.gap, max(edge + rank.gap - _span(rest[g], DIRECTIONS[s])[0] for g, s in groups))
            stood: list[tuple[str, Box]] = []
            for g, s in sorted(groups, key=lambda x: (rank.roles.index(x[0].role), x[0])):
                d, box = dist, shifted(rest[g], tuple(c * dist for c in DIRECTIONS[s]))
                # neighbours that run into each other are staggered along the lane, in the order the template lists them;
                # units of one role keep the spacing they have when assembled
                while blockers := [b for role, b in stood if role != g.role and _depth(b, box) > OVERLAP_MM]:
                    d = max(_span(b, DIRECTIONS[s])[1] for b in blockers) + rank.gap - _span(rest[g], DIRECTIONS[s])[0]
                    box = shifted(rest[g], tuple(c * d for c in DIRECTIONS[s]))
                stood.append((g.role, box))
                out.offsets[g] = tuple(c * d for c in DIRECTIONS[s])
                out.lane[g] = s
            edge = max(_span(out.final(g), DIRECTIONS[s])[1] for g, s in groups)
            travel = max(sum(map(abs, out.offsets[g])) for g, _ in groups)

    present = [(s, sorted(g for g in members if exceptions.leaves_before.get(str(g), g.role) in s.roles)) for s in template.stages]
    for g in members:
        if move := exceptions.apart.get(str(g)):
            out.offsets[g] = tuple(a + b for a, b in zip(out.offsets[g], _lead(rest[g], move)))
    unknown = set(exceptions.labels) - {s.id for s in template.stages}
    if unknown:
        raise ValueError(f"explode.json names stages the template does not have: {sorted(unknown)}")
    present = [(replace(s, label=exceptions.labels.get(s.id, s.label)), gs) for s, gs in present if gs]
    if turns:
        present.insert(0, (exceptions.opening, sorted(turns)))
    weight = [1.0 + 0.25 * math.sqrt(len(gs)) for _, gs in present]
    t = 0.0
    for (s, gs), w in zip(present, weight):
        end = t + w / sum(weight)
        out.stages.append({"id": s.id, "label": s.label, "start": round(t, 4), "end": round(end, 4),
                           "groups": [str(g) for g in gs]})
        t = end
    return out


# ---------------------------------------------------------------------------------------------------- clip
STAGE_SECONDS = 2.0   # mean length of a stage in the baked clip
STEP_OVERLAP = 0.5    # each step of a stage starts when the one before it is this far along
LEAD_SHARE = 0.3      # of a step, for stepping aside first; and again for coming back into line
HOLD = 0.04           # share of the clip that rests on the finished layout
OPEN_SHARE = 0.85     # of an opening stage, for the turn itself; then the parts stand open for a moment


def _moves(lead) -> list[Mapping[str, float]]:
    """The steps of a `lead_mm` entry: one move, or a list of them."""
    return [lead] if isinstance(lead, Mapping) else list(lead)


def _lead(rest: Box, lead: Mapping[str, float]) -> Vec:
    """A `lead_mm` entry as a vector; a group that lies across the centre line has no outboard
    side to step to, so its entry names `left` or `right`."""
    side = None if rest[1] < 0 < rest[4] else "left" if rest[1] >= 0 else "right"
    steps = [(DIRECTIONS[side if d == "outboard" else d], mm) for d, mm in lead.items() if d != "outboard" or side]
    return tuple(float(sum(mm * d[k] for d, mm in steps)) for k in range(3))


def clip_plan(layout: Layout, template: Template, exceptions: Exceptions = Exceptions()) -> Plan:
    """The layout as a clip: stages in template order and, inside a stage, roles in the order the stage lists them.

    Roles that are listed next to each other and share a rank leave together, and so do both banks. A role with a
    `lead_mm` first steps aside by that much (off a stud, out of a bore), then takes its lane, and is back in line at
    the end: the finished layout does not depend on it.
    """
    lead_of = {r: v for ranks in template.lanes.values() for rank in ranks for r, v in rank.lead.items()} | dict(exceptions.lead)
    rank_of = {r: (lane, k) for lane, ranks in template.lanes.items() for k, rank in enumerate(ranks) for r in rank.roles}
    duration = round(STAGE_SECONDS * len(layout.stages) / (1 - HOLD), 1)
    plan = Plan(duration=duration)
    by_name = {str(g): g for g in layout.members}
    listed = {s.id: s.roles for s in template.stages}
    for k, stage in enumerate(layout.stages, 1):
        t0, t1 = (stage[e] * duration * (1 - HOLD) for e in ("start", "end"))
        plan.stages.append({"id": stage["id"], "label": stage["label"],
                            "start": round(t0 / duration, 4), "end": round(t1 / duration, 4)})
        if layout.turns and stage["id"] not in listed:
            plan.turns = {part: replace(turn, t0=t0, t1=t0 + OPEN_SHARE * (t1 - t0))
                          for g, turn in layout.turns.items() for part in layout.members[g]}
            continue
        steps: list[list[PartRole]] = []
        last = None
        for role in listed[stage["id"]]:
            if early := [by_name[n] for n in stage["groups"] if exceptions.leaves_before.get(n) == role]:
                steps.append(early)
                last = None
            groups = [by_name[n] for n in stage["groups"] if by_name[n].role == role and n not in exceptions.leaves_before]
            if not groups:
                continue
            if rank_of[role] == last:
                steps[-1] += groups
            else:
                steps.append(groups)
            last = rank_of[role]
        length = (t1 - t0) / (1 + (len(steps) - 1) * STEP_OVERLAP)
        for n, groups in enumerate(steps):
            a = t0 + n * STEP_OVERLAP * length
            for g in groups:
                moves = [Move(layout.offsets[g], a, a + length)]
                leads = [step for move in _moves(lead_of.get(f"{g.role}:{g.unit}", lead_of.get(g.role, {}))) if any(step := _lead(layout.rest[g], move))]
                if leads:
                    lead = tuple(map(sum, zip(*leads)))
                    b, far = a, sum(math.hypot(*step) for step in leads)
                    moves = []
                    for step in leads:
                        began, b = b, b + LEAD_SHARE * length * math.hypot(*step) / far
                        moves.append(Move(step, began, b))
                    moves += [Move(layout.offsets[g], b, a + length),
                              Move(tuple(-c for c in lead), a + (1 - LEAD_SHARE) * length, a + length)]
                for part in layout.members[g]:
                    plan.moves[part] = list(moves)
                    plan.layer[part] = k
    for part in [p for g, names in layout.members.items() if g.role in layout.anchor for p in names] + layout.hidden:
        plan.moves[part], plan.layer[part] = [], 0
    return plan


# ---------------------------------------------------------------------------------------------------- checks
def overlapping_groups(boxes: Mapping[PartRole, Box], tol: float = OVERLAP_MM) -> list[tuple[PartRole, PartRole, float]]:
    """Pairs of groups whose boxes run into each other, with the smallest overlap (mm)."""
    keys, hits = sorted(boxes), []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            depth = _depth(boxes[a], boxes[b])
            if depth > tol:
                hits.append((a, b, round(depth, 1)))
    return hits


def problems(layout: Layout) -> list[str]:
    """What keeps a layout from being accepted; an empty list is a pass."""
    out = [f"groups overlap at the end: {a} and {b} ({d} mm)"
           for a, b, d in overlapping_groups({g: layout.final(g) for g in layout.members})
           if a.role != b.role or layout.offsets[a] != layout.offsets[b]]
    out += [f"group never moves: {g}" for g in sorted(layout.members)
            if g.role not in layout.anchor and not any(layout.offsets[g])]
    spans = [s["end"] - s["start"] for s in layout.stages]
    if spans and max(spans) > STAGE_RATIO * min(spans):
        out.append(f"stage times are unbalanced: longest is {max(spans) / min(spans):.1f} times the shortest")
    return out
