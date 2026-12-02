"""MEDIS Option B Exploded-View Solver & Collision Auditor (`docs/exploded-view-standard.md`).

Computes methodical, non-intersecting, consistent-gap exploded trajectories from:
  1. A fixed anchor core (stationary reference, e.g. crankshaft).
  2. A declarative disassembly precedence tree (`tier`, `axis`, optional `sub_step` L-path, `gap_mm`).
  3. Actual 3D part bounding boxes (`BBox`) stacked along each extraction axis so
     outer parts always clear inner parts by a uniform target gap (zero magic numbers).
  4. Sequential per-tier time windows (`0..duration`) so outer tiers finish clearing
     before inner tiers begin moving.
  5. Automated transit + tier-boundary held-pose AABB collision auditing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math


Vec3 = tuple[float, float, float]


@dataclass(frozen=True)
class BBox:
    """Axis-aligned 3D bounding box (any consistent length unit: mm or m)."""

    lo: Vec3
    hi: Vec3

    def shifted(self, delta: Vec3) -> BBox:
        return BBox(
            (self.lo[0] + delta[0], self.lo[1] + delta[1], self.lo[2] + delta[2]),
            (self.hi[0] + delta[0], self.hi[1] + delta[1], self.hi[2] + delta[2]),
        )

    def project(self, axis: Vec3) -> tuple[float, float]:
        """Min and max scalar projection of this AABB onto unit vector `axis`."""
        corners = (
            (self.lo[0], self.lo[1], self.lo[2]),
            (self.lo[0], self.lo[1], self.hi[2]),
            (self.lo[0], self.hi[1], self.lo[2]),
            (self.lo[0], self.hi[1], self.hi[2]),
            (self.hi[0], self.lo[1], self.lo[2]),
            (self.hi[0], self.lo[1], self.hi[2]),
            (self.hi[0], self.hi[1], self.lo[2]),
            (self.hi[0], self.hi[1], self.hi[2]),
        )
        dots = [c[0] * axis[0] + c[1] * axis[1] + c[2] * axis[2] for c in corners]
        return min(dots), max(dots)

    def intersects(self, other: BBox, tol: float = 1e-4) -> bool:
        return all(
            min(a_hi, b_hi) > max(a_lo, b_lo) + tol
            for a_lo, a_hi, b_lo, b_hi in zip(self.lo, self.hi, other.lo, other.hi)
        )


def _norm(v: Vec3) -> Vec3:
    mag = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if mag < 1e-12:
        return (0.0, 0.0, 0.0)
    return (v[0] / mag, v[1] / mag, v[2] / mag)


def _add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(v: Vec3, s: float) -> Vec3:
    return (v[0] * s, v[1] * s, v[2] * s)


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


@dataclass(frozen=True)
class ExplodeRule:
    """Declarative disassembly rule for a single part or logical group."""

    part_id: str
    tier: int                         # 1 = outermost (moves first), higher = inner; 0 = fixed anchor
    axis: Vec3                        # Primary mating/fastener extraction direction
    gap: float = 0.030                # Target clearance gap in same unit as BBox (default 30 mm = 0.030 m)
    sub_step_axis: Vec3 | None = None # Optional initial L-path flange withdrawal direction
    sub_step_dist: float = 0.0        # Initial withdrawal distance before primary axis move
    group_key: str = ""               # Parts with same group_key & tier move as one rigid subassembly


@dataclass(frozen=True)
class ExplodeTrajectory:
    """Solved piecewise-linear / eased translation keyframes for one part."""

    part_id: str
    tier: int
    times: tuple[float, ...]
    offsets: tuple[Vec3, ...]         # Delta translations relative to assembled rest pose

    def evaluate(self, t: float) -> Vec3:
        if t <= self.times[0]:
            return self.offsets[0]
        if t >= self.times[-1]:
            return self.offsets[-1]
        for i in range(len(self.times) - 1):
            t0, t1 = self.times[i], self.times[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(t1 - t0, 1e-9)
                a, b = self.offsets[i], self.offsets[i + 1]
                return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)
        return self.offsets[-1]


@dataclass(frozen=True)
class CollisionFinding:
    part_a: str
    part_b: str
    time: float
    kind: str  # "transit" or "held_pose"


@dataclass
class ExplodeSolution:
    duration: float
    tier_windows: dict[int, tuple[float, float]]
    trajectories: dict[str, ExplodeTrajectory] = field(default_factory=dict)

    def stages(self, tier_labels: dict[int, tuple[str, str]] | None = None) -> list[dict]:
        """Build 4212.animated-study/v1 stage stops aligned 1-to-1 with tier boundaries."""
        labels = tier_labels or {}
        stops = [{"progress": 0, "label": "Assembled", "note": "Every part in its assembled place."}]
        for tier in sorted(self.tier_windows):
            _, t_end = self.tier_windows[tier]
            pct = round(100.0 * t_end / self.duration)
            title, note = labels.get(tier, (f"Tier {tier} separated", ""))
            stops.append({"progress": pct, "label": title, "note": note})
        if stops[-1]["progress"] != 100:
            stops[-1]["progress"] = 100
        return stops


def _union_bbox(boxes: list[BBox]) -> BBox:
    return BBox(
        (min(b.lo[0] for b in boxes), min(b.lo[1] for b in boxes), min(b.lo[2] for b in boxes)),
        (max(b.hi[0] for b in boxes), max(b.hi[1] for b in boxes), max(b.hi[2] for b in boxes)),
    )


def solve_exploded_view(
    boxes: dict[str, BBox],
    rules: list[ExplodeRule],
    *,
    duration: float = 5.0,
    samples_per_tier: int = 8,
) -> ExplodeSolution:
    """Compute staged, bounding-box-stacked exploded trajectories with consistent gaps.

    Parts sharing the same quantized extraction axis are ordered innermost-to-outermost
    (higher tier -> lower tier, then smaller projection -> larger projection) so each
    outer layer's final offset clears every inner layer's shifted bounding box by at
    least `rule.gap`.
    """
    active_tiers = sorted({r.tier for r in rules if r.tier > 0})
    n_tiers = max(len(active_tiers), 1)
    tier_windows: dict[int, tuple[float, float]] = {}
    for idx, tier in enumerate(active_tiers):
        tier_windows[tier] = (duration * idx / n_tiers, duration * (idx + 1) / n_tiers)

    # Collapse rigid subassembly groups into union boxes for stack-up math
    groups: dict[tuple[int, str], list[ExplodeRule]] = {}
    for r in rules:
        if r.part_id not in boxes:
            continue
        key = (r.tier, r.group_key or r.part_id)
        groups.setdefault(key, []).append(r)

    # Compute anchor bounding box (tier 0)
    anchor_boxes = [boxes[r.part_id] for r in rules if r.tier == 0 and r.part_id in boxes]
    anchor_bb = _union_bbox(anchor_boxes) if anchor_boxes else None

    # Bucket moving groups by quantized extraction direction
    axis_buckets: dict[tuple[int, int, int], list[tuple[int, str, list[ExplodeRule], Vec3, BBox]]] = {}
    for (tier, gkey), member_rules in groups.items():
        if tier <= 0:
            continue
        axis = _norm(member_rules[0].axis)
        if axis == (0.0, 0.0, 0.0):
            continue
        q = (round(axis[0] * 10), round(axis[1] * 10), round(axis[2] * 10))
        gbox = _union_bbox([boxes[m.part_id] for m in member_rules])
        axis_buckets.setdefault(q, []).append((tier, gkey, member_rules, axis, gbox))

    # Stack innermost -> outermost along each extraction axis using actual BBox projections
    final_offsets: dict[str, Vec3] = {r.part_id: (0.0, 0.0, 0.0) for r in rules if r.part_id in boxes}
    for items in axis_buckets.values():
        axis = items[0][3]
        # Innermost first: descending tier number (e.g. Tier 5 before Tier 1), then inner projection
        items.sort(key=lambda item: (-item[0], item[4].project(axis)[0]))
        prev_max = anchor_bb.project(axis)[1] if anchor_bb is not None else -1e9
        for tier, _, member_rules, ax, gbox in items:
            gap = max(m.gap for m in member_rules)
            lo_proj, hi_proj = gbox.project(ax)
            needed = max(0.0, (prev_max + gap) - lo_proj)
            delta = _scale(ax, needed)
            prev_max = hi_proj + needed
            for m in member_rules:
                sub = _scale(_norm(m.sub_step_axis), m.sub_step_dist) if m.sub_step_axis else (0.0, 0.0, 0.0)
                final_offsets[m.part_id] = _add(sub, delta)

    # Emit staged eased trajectories (outer tier 1 moves in window 0, inner tiers wait)
    sol = ExplodeSolution(duration=duration, tier_windows=tier_windows)
    for r in rules:
        if r.part_id not in boxes:
            continue
        if r.tier <= 0:
            sol.trajectories[r.part_id] = ExplodeTrajectory(r.part_id, 0, (0.0, duration), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)))
            continue
        t_start, t_end = tier_windows[r.tier]
        total = final_offsets[r.part_id]
        sub = _scale(_norm(r.sub_step_axis), r.sub_step_dist) if r.sub_step_axis and r.sub_step_dist > 0 else None
        times_list: list[float] = []
        offs_list: list[Vec3] = []
        if t_start > 0.0:
            times_list.append(0.0)
            offs_list.append((0.0, 0.0, 0.0))
        fracs = sorted({k / samples_per_tier for k in range(samples_per_tier + 1)} | ({0.35} if sub is not None else set()))
        for frac in fracs:
            t_k = t_start + (t_end - t_start) * frac
            if sub is not None:
                # 2-segment L-path: first 35% withdraws along flange normal, remaining 65% along primary axis
                if frac <= 0.35:
                    s = _smoothstep(frac / 0.35)
                    off = _scale(sub, s)
                else:
                    s = _smoothstep((frac - 0.35) / 0.65)
                    rem = (total[0] - sub[0], total[1] - sub[1], total[2] - sub[2])
                    off = _add(sub, _scale(rem, s))
            else:
                off = _scale(total, _smoothstep(frac))
            times_list.append(round(t_k, 5))
            offs_list.append(off)
        if t_end < duration:
            times_list.append(duration)
            offs_list.append(total)
        sol.trajectories[r.part_id] = ExplodeTrajectory(r.part_id, r.tier, tuple(times_list), tuple(offs_list))
    return sol


def audit_explode_trajectories(
    boxes: dict[str, BBox],
    solution: ExplodeSolution,
    *,
    ignore_groups: dict[str, str] | None = None,
    transit_samples: int = 24,
    tol: float = 1e-4,
) -> list[CollisionFinding]:
    """Audit all transit frames and tier-boundary held poses for AABB intersections.

    Pairs that already overlap at t=0 (assembled mating contact) or belong to the
    same rigid `ignore_groups` key are skipped so only genuine explode collisions
    are reported.
    """
    groups = ignore_groups or {}
    ids = sorted(pid for pid in solution.trajectories if pid in boxes)
    # Record pairs already overlapping in the assembled pose (t=0)
    rest_overlap = set()
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if groups.get(a) and groups.get(a) == groups.get(b):
                rest_overlap.add((a, b))
            elif boxes[a].intersects(boxes[b], tol=tol):
                rest_overlap.add((a, b))

    held_times = {round(t_end, 5) for _, t_end in solution.tier_windows.values()}
    sample_times = sorted(
        held_times | {round(solution.duration * k / transit_samples, 5) for k in range(1, transit_samples + 1)}
    )
    findings: list[CollisionFinding] = []
    seen_pairs = set()
    for t in sample_times:
        kind = "held_pose" if t in held_times else "transit"
        posed = {pid: boxes[pid].shifted(solution.trajectories[pid].evaluate(t)) for pid in ids}
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if (a, b) in rest_overlap or (a, b, kind) in seen_pairs:
                    continue
                if posed[a].intersects(posed[b], tol=tol):
                    seen_pairs.add((a, b, kind))
                    findings.append(CollisionFinding(a, b, t, kind))
    return findings
