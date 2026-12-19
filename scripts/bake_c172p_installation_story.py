#!/usr/bin/env python3
"""Bake the C172P (17274010) installation "layer by layer" study into an animated GLB.

Starts from the whole firewall-forward installation (`c172p_installation.installation_parts`:
O-320-D2J with its moving parts, propeller and spinner, cowling, baffles and oil cooler, airbox,
filter and exhaust) and bakes three glTF clips:

  1. `operating-cycle` (6 s, 720 deg, loops): everything installed and closed; propeller, spinner
     and crankshaft turn, pistons, rods, valves, camshaft and timing idlers follow the crank, the alternator
     turns.
  2. `exploded` (the layered teardown, `EXPLODED_DURATION` s), with the engine running at first:
       0  running, cowling closed
       1  cowling opens and moves away (upper up, lower down, firewall aft)
       2  baffles and oil cooler move away
       3  intake (airbox, filter, carburetor, runners) and exhaust move away
       4  ignition harness, spark plugs and tubing move away
       5  accessories move away (magnetos, alternator, starter, oil filter...)
          the engine runs down and stops at its rest pose
       6  cylinder assemblies slide off the pistons; rod caps drop; pistons and rods withdraw
       7  crankcase halves part, camshaft lifts, sump and accessory housing move away
       8  crankshaft and propeller, alone, turn two revolutions
       9  propeller comes off the crank as in the front-stack study (spinner dome, bolts
          unthreading, forward bulkhead, propeller, dowels and aft bulkhead, spacer, ring gear)
  3. `reassembly`: the same path back. Positions retrace the exploded clip in reverse time, but the
     crank still turns forwards (it is not the exploded clip played backwards).

Every motion is a function of two things: the crank angle (which drives pistons, rods, valves,
camshaft, alternator, propeller) and each part's exit path (a list of straight moves). The
renderer `tools/story-render/render_story.mjs` turns the clips into a video and fades each layer
out once it has moved clear.

Usage:
  python scripts/bake_c172p_installation_story.py --out <dir>             # build CAD, export, bake
  python scripts/bake_c172p_installation_story.py --out <dir> --source <raw.glb>       # re-bake an exported GLB
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from engines.lycoming_io320_b1a import interfaces as I_B1A  # noqa: E402
from engines.lycoming_io320_b1a.spec import S as S_B1A  # noqa: E402
from engines.lycoming_o320_d2j import interfaces as D2J_I  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import layer_of  # noqa: E402
from scripts.bake_o320_web_release import (  # noqa: E402
    GlbAnimator,
    _crankpin_and_rod_state,
    _load_glb,
    _merge_mesh_primitives,
    _node_world_bbox_m,
    _pack_glb,
    _q_axis_x,
    _qmul,
    _qrot,
    _recenter_node_mesh_to_pivot,
    _sha256,
    _smoothstep,
)
import valvetrain_motion as VM  # noqa: E402
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN, pivot_m  # noqa: E402

REST_CRANK_DEG = 30.0          # pose the CAD is built in (standalone engine rest pose)
OP_DURATION = 6.0
SAMPLE_HZ = 30.0               # keyframe rate while the crank turns (<= 6 deg a key at full speed)
MOVE_SAMPLES = 10              # keys per straight move (smoothstep eased)
SIGN = D2J_I.CRANK_ROTATION_SIGN

# --------------------------------------------------------------------------- timeline (s)
# Stage windows of the exploded clip; reassembly runs the same windows backwards.
STAGES: list[tuple[str, float, float, str]] = [
    ("running", 0.0, 5.0, "Engine running, cowling closed"),
    ("cowling", 5.0, 9.5, "Cowling opens and moves away"),
    ("baffles", 9.5, 12.5, "Baffles and oil cooler move away"),
    ("intake_exhaust", 12.5, 15.5, "Intake and exhaust move away"),
    ("harness_tubing", 15.5, 18.5, "Ignition harness, plugs and tubing move away"),
    ("accessories", 18.5, 21.5, "Accessories move away"),
    ("rundown", 21.5, 23.5, "Engine runs down and stops"),
    ("cylinders", 23.5, 29.5, "Cylinders, pistons and rods come off"),
    ("crankcase", 29.5, 33.0, "Crankcase parts"),
    ("crank_spin", 33.0, 37.0, "Crankshaft and propeller turn on their own"),
    ("propeller", 37.0, 47.0, "Propeller comes off the crankshaft"),
    ("hold", 47.0, 48.0, "Crankshaft alone"),
]
EXPLODED_DURATION = STAGES[-1][2]
STAGE = {name: (t0, t1) for name, t0, t1, _ in STAGES}

# Crank turns (deg) in the two spinning spans: whole 4-stroke cycles, so the engine stops at its
# rest pose and the pistons, valves and camshaft come back to where the CAD put them.
RUN_SPAN = (0.0, STAGE["rundown"][1])
RUN_DEG = 720.0 * 5
SOLO_SPAN = STAGE["crank_spin"]
SOLO_DEG = 720.0


def _trapezoid(u: float, accel: float = 0.15) -> float:
    """Position along a trapezoidal speed profile, 0..1 (smooth start, cruise, smooth stop)."""
    u = min(max(u, 0.0), 1.0)
    vmax = 1.0 / (1.0 - accel)
    if u < accel:
        return 0.5 * vmax * u * u / accel
    if u <= 1.0 - accel:
        return 0.5 * vmax * accel + vmax * (u - accel)
    d = 1.0 - u
    return 1.0 - 0.5 * vmax * d * d / accel


def crank_angle_exploded(t: float) -> float:
    """Crank angle (deg, from the rest pose) at time t of the exploded clip."""
    a = RUN_DEG * _trapezoid((t - RUN_SPAN[0]) / (RUN_SPAN[1] - RUN_SPAN[0]))
    if t > SOLO_SPAN[0]:
        a += SOLO_DEG * _trapezoid((t - SOLO_SPAN[0]) / (SOLO_SPAN[1] - SOLO_SPAN[0]))
    return a


TOTAL_DEG = RUN_DEG + SOLO_DEG


def crank_angle_reassembly(t: float) -> float:
    """Crank angle in the reassembly clip: positions retrace, the crank still turns forwards."""
    return TOTAL_DEG - crank_angle_exploded(EXPLODED_DURATION - t)


def spin_sample_times(duration: float, spans: list[tuple[float, float]]) -> list[float]:
    times = []
    for a, b in spans:
        n = max(2, int(math.ceil((b - a) * SAMPLE_HZ)))
        times += [a + (b - a) * k / n for k in range(n + 1)]
    return [t for t in times if 0.0 <= t <= duration]


# --------------------------------------------------------------------------- exit paths
@dataclass(frozen=True)
class Move:
    """Straight move `vec_m` (engine frame, metres) eased over [t0, t1] of the exploded clip."""

    vec_m: tuple[float, float, float]
    t0: float
    t1: float


@dataclass
class Part:
    old_idx: int
    name: str
    layer: str
    center_m: tuple[float, float, float]
    moves: list[Move] = field(default_factory=list)
    spin: tuple[float, float, float] | None = None      # bolt unthreading: (turns, t0, t1)
    kind: str = "static"                                  # crank | piston | rod | valve | cam | alt | gear | static
    cyl: int = 0
    valve_train: tuple[str, int, str] | None = None        # (role, cylinder, side) when kind == "valve"
    gear: str | None = None                                # GEAR_TRAIN key when kind == "gear"


def _window(stage: str, a: float, b: float) -> tuple[float, float]:
    """Sub-window [a, b] (fractions) of a stage."""
    t0, t1 = STAGE[stage]
    return t0 + (t1 - t0) * a, t0 + (t1 - t0) * b


def _side(v: float) -> float:
    return 1.0 if v >= 0.0 else -1.0


def _prop_schedule(base: str) -> tuple[tuple[float, float, float], tuple[float, float], float] | None:
    """Propeller removal (front-stack study order), mapped onto the `propeller` stage window.

    Returns (move in metres, (t0, t1) fractions of the stage, unthreading turns)."""
    if base == "0550236-8_Spinner_Dome":
        return (1.065, 0, 0), (0.00, 0.14), 0.0
    if base.startswith("A2513-38_"):
        return (0.875, 0, 0), (0.14, 0.32), 4.0
    if base.startswith("A1638-11_"):
        return (0.615, 0, 0), (0.25, 0.35), 0.0
    if base == "0550321-4_Spinner_Bulkhead_Fwd":
        return (0.520, 0, 0), (0.35, 0.46), 0.0
    if base.startswith("1C160_DTM7557_"):
        return (0.460, 0, 0), (0.46, 0.60), 0.0
    if base.startswith("A2973-6_"):
        return (0.380, 0, 0), (0.60, 0.69), 0.0
    if base == "0550321-10_Spinner_Bulkhead_Aft":
        return (0.310, 0, 0), (0.63, 0.72), 0.0
    if base == "C-4516_Propeller_Spacer":
        return (0.225, 0, 0), (0.72, 0.85), 0.0
    if base.startswith(("74414", "72566")):
        return (0.165, 0, 0), (0.85, 1.00), 0.0
    return None


def plan_part(p: Part) -> None:
    """Fill in `kind`, `moves` and `spin` for one part from its layer, name and position."""
    low = p.name.lower()
    cx, cy, cz = p.center_m

    # --- motion driven by the crank angle
    if p.layer == "crankshaft_propeller":
        p.kind = "crank"
        base = p.name.split("__", 1)[1] if "__" in p.name else p.name
        sched = _prop_schedule(base)
        if sched is not None:
            vec, (a, b), turns = sched
            t0, t1 = _window("propeller", a, b)
            p.moves.append(Move(vec, t0, t1))
            if turns:
                p.spin = (turns, t0, t1)
        return
    for n in (1, 2, 3, 4):
        if low.startswith(f"pistonrod_cyl{n}__"):
            p.cyl = n
            p.kind = "rod" if "conrod" in low else "piston"
        if low.startswith(f"cylinder_{n}__"):
            p.cyl = n
    # Valve trains (tappets, pushrods, rockers, valves): driven by the cam lobes, scripts/valvetrain_motion.py.
    center_mm = (cx * 1000.0, cy * 1000.0, cz * 1000.0) if VM.node_center_needed(p.name) else None
    chain = VM.classify(p.name, center_mm)
    if chain is not None:
        p.kind = "valve"
        p.valve_train = chain
    if low.startswith("valvetrain__") and any(k in low for k in ("camshaft", "cam_gear", "cam_lobe", "cam_journal", "tachometer_drive")):
        p.kind = "cam"
    if low in (
        "c172p_28v_alternator_v_belt_pulley_study",
        "c172p_28v_alternator_external_cooling_fan",
        "c172p_28v_alternator_rotor_shaft",
        "c172p_28v_alternator_claw_pole_rotor_envelope",
    ):
        p.kind = "alt"
    # Timing idlers (and anything else in the gear-train graph not already turned above, such as the oil-pump
    # drive shaft keyed into the crank gear): turned at the speed the graph gives, about their own shaft (#205).
    hit = GEAR_TRAIN.match(p.name)
    if hit is not None and p.kind == "static":
        p.kind = "gear"
        p.gear = hit[0].key

    # --- exit path by layer
    L = p.layer
    if low.startswith("mount__") and "_firewall_mount_" not in low:
        _plan_mount_part(p, low)
        return
    # The filter cover screws engage the raised seat. Keep the whole pan and
    # element on the lower cowl while retaining their induction catalogue group.
    chin_filter = low.startswith((
        "induction__0552163-", "induction__c294510-", "induction__s1853-1_filter_fastener_",
        "induction__an509-10r8_cover_screw_",
    ))
    if L == "cowling" or chin_filter:
        if low.startswith("mount__") and "firewall_mount_bolt" in low:
            # AN6 mount-to-firewall bolts: their heads are aft of the firewall, so they withdraw
            # aft along their own axis, ahead of the firewall all the way (farther, earlier).
            p.moves.append(Move((-1.80, 0, 0), *_window("cowling", 0.60, 0.80)))
        elif low.startswith("mount__") and ("firewall_mount_nut" in low or "firewall_mount_washer" in low):
            # Nut and washer off the forward end of the bolt first, then outboard.
            p.moves.append(Move((0.03, 0, 0), *_window("cowling", 0.45, 0.52)))
            if cz > 0:
                p.moves.append(Move((0, _side(cy) * 0.40, 0), *_window("cowling", 0.52, 0.62)))
            else:  # outboard of the lower lugs is the MS3506-1 receptacle
                p.moves.append(Move((0, 0, -0.40), *_window("cowling", 0.52, 0.62)))
        elif low.startswith(("cowl__firewall", "firewall__", "ducting__", "plumbing__")):
            # Firewall and its forward-mounted valve box / fuel strainer leave aft together (1.6 m).
            p.moves.append(Move((-1.60, 0, 0), *_window("cowling", 0.75, 1.0)))
        elif not chin_filter and (cz > 0.012 or "upper" in low or "oil_door" in low or "oil_access" in low or "placard" in low):
            p.moves.append(Move((0, 0, 0.06), *_window("cowling", 0.00, 0.20)))
            p.moves.append(Move((0, 0, 0.80), *_window("cowling", 0.20, 0.65)))
        else:
            p.moves.append(Move((0, 0, -0.06), *_window("cowling", 0.15, 0.35)))
            p.moves.append(Move((0, 0, -0.80), *_window("cowling", 0.35, 0.80)))
    elif L == "baffles" and low.startswith("battery__"):
        # The battery bay (tray, battery, contactors and hoods, receptacle, and the short cables
        # between them) leaves as one rigid group as soon as the firewall has gone, before the
        # mount and the lower ignition leads: its parts never move relative to each other, so a
        # cable cannot pass through a contactor or its hood.
        p.moves.append(Move((-0.65, 0.30, 0), *_window("baffles", 0.0, 0.30)))
    elif L == "baffles" and low.startswith("plumbing__"):
        # -8 oil cooler hoses detach aft before the 8406R oil cooler lifts out with the baffles.
        p.moves.append(Move((-0.85, 0, 0), *_window("baffles", 0.0, 0.14)))
    elif L == "baffles" and low.startswith("ducting__"):
        if "0555309_cabin_heat" in low:
            # Baffle takeoff collar rides up with 0555309-1 RH rear baffle.
            p.moves.append(Move((0, 0, 0.70), *_window("baffles", 0.15, 1.0)))
            p.moves.append(Move((0, -0.15, 0), *_window("baffles", 0.15, 1.0)))
        else:
            p.moves.append(Move((-0.85, -0.15, 0), *_window("baffles", 0.0, 0.14)))
    elif L == "baffles" and ("0555211-9_baffle_rear_vertical_lh" in low or "ms35489-18_grommet_rear_lh" in low):
        # Its notch (and the grommet in it) closes round the upper-left isolator stack and truss
        # cup: it waits until the pilot, the last piece of that stack, has gone.
        p.moves.append(Move((0, 0, 0.60), *_window("accessories", MOUNT_PILOT[2], 1.0)))
    elif L == "baffles":
        if "intercyl" in low or "inter_cyl" in low or "tie_rod" in low or "0450277" in low:
            p.moves.append(Move((0, 0, -0.65), *_window("baffles", 0.0, 0.8)))
        else:
            p.moves.append(Move((0, 0, 0.70), *_window("baffles", 0.15, 1.0)))
            p.moves.append(Move((0, _side(cy) * 0.15, 0), *_window("baffles", 0.15, 1.0)))
    elif L == "intake_exhaust" and low.startswith("battery__"):
        # KA12 (starter) and C611503 (alternator B-lead) run below the exhaust risers and intake
        # flanges: they go first, ahead of both. C611503 goes straight down. KA12 is threaded
        # between induction pipe #2, the lower harness loop clamp and riser #2: outboard and down
        # is the least bad straight path, and it still grazes the pipe and clamp (open item).
        if "ka12" in low:
            p.moves.append(Move((0, 0.50, -0.30), *_window("intake_exhaust", 0.0, 0.25)))
        else:
            p.moves.append(Move((0, 0, -0.75), *_window("intake_exhaust", 0.0, 0.25)))
    elif L == "intake_exhaust" and low.startswith("plumbing__"):
        p.moves.append(Move((-0.55, 0, -0.45), *_window("intake_exhaust", 0.0, 0.35)))
    elif L == "intake_exhaust":
        early = low.startswith(("exhaust__", "ducting__"))
        a, b = (0.0, 0.7) if early else (0.3, 1.0)
        p.moves.append(Move((0, 0, -0.75), *_window("intake_exhaust", a, b)))
    elif L == "harness_tubing":
        if low.startswith("plumbing__"):
            p.moves.append(Move((-0.75, 0, 0), *_window("harness_tubing", 0.0, 0.70)))
        elif low.startswith("sparkplug__"):
            p.moves.append(Move((0, _side(cy) * 0.30, 0), *_window("harness_tubing", 0.35, 1.0)))
        elif cz < -0.05:
            p.moves.append(Move((0, 0, -0.55), *_window("harness_tubing", 0.0, 0.75)))
        else:
            p.moves.append(Move((0, 0, 0.60), *_window("harness_tubing", 0.0, 0.75)))
    elif L == "accessories":
        if "breather_draft" in low:
            # Under the truss's arched top tube: up only once the truss has gone.
            p.moves.append(Move((0, 0, 0.50), *_window("accessories", MOUNT_TRUSS_WINDOW[1], 0.95)))
        elif cz > 0.10:
            p.moves.append(Move((0, 0, 0.50), *_window("accessories", 0.0, 0.85)))
        elif cx < -0.45:
            p.moves.append(Move((-0.65, 0, 0), *_window("accessories", 0.0, 0.85)))
        else:
            p.moves.append(Move((0, _side(cy) * 0.25, -0.50), *_window("accessories", 0.15, 1.0)))
    elif L == "cylinders":
        n = p.cyl or _nearest_cylinder(cx)
        bank = I_B1A.CYLINDERS[n].bank_sign
        if low.startswith(f"pistonrod_cyl{n}__") and any(k in low for k in ("conrod_cap", "conrod_bolt", "conrod_nut")):
            # Cap, bolts and nuts: away from the pin towards the crank axis, then down between
            # the cheeks of their own throw.
            p.moves.append(Move((0, -bank * 0.022, 0), *_window("cylinders", 0.45, 0.55)))
            p.moves.append(Move((0, 0, -0.55), *_window("cylinders", 0.55, 0.75)))
        elif low.startswith(f"pistonrod_cyl{n}__"):
            p.moves.append(Move((0, bank * 0.38, 0), *_window("cylinders", 0.75, 1.0)))
        else:
            p.moves.append(Move((0, bank * 0.62, 0), *_window("cylinders", 0.0, 0.45)))
    elif L == "crankcase":
        if p.kind == "cam" or (low.startswith("valvetrain__") and cz > 0.03):
            p.moves.append(Move((0, 0, 0.45), *_window("crankcase", 0.35, 1.0)))
        elif low.startswith("acchousing__") or cx < -0.53:
            p.moves.append(Move((-0.55, 0, 0), *_window("crankcase", 0.0, 0.6)))
        elif cz < -0.09:
            p.moves.append(Move((0, 0, -0.55), *_window("crankcase", 0.0, 0.6)))
        elif low.startswith("valvetrain__"):
            p.moves.append(Move((0, _side(cy) * 0.45, 0.25), *_window("crankcase", 0.35, 1.0)))
        else:
            p.moves.append(Move((0, _side(cy) * 0.55, 0), *_window("crankcase", 0.2, 1.0)))


# The 0551023-1 mount and its four Lord J-9613-49 isolator stacks leave in the accessories stage,
# after the ignition leads: the leads wrap round behind the isolators to the magnetos, so the truss
# cannot go aft while they are there. (The lower leads and the long starter and alternator cables
# also lie on the truss's lower tubes, so they cannot come down cleanly before it goes either; that
# circle is an open item, see the C172P firewall/mount dossier, PR #63 review fixes.)
# Each truss cup is captive between an isolator's forward and aft bonded plates, and the four ear
# axes are canted differently, so no straight move clears a stack that is still in the crankcase
# ear. What passes through the ear comes out along the ear axis first; the rest of each stack never
# moves relative to the truss and rides out with it; the pilot, which sits in the ear's counterbore
# behind the forward plate, follows along its axis once the truss has gone:
#   forward nut and washer        off the bolt (along the axis, toward the engine), then wait
#   AN7 bolt, snubber, spacer      out along the axis, away from the engine, then with the truss
#   aft half, forward body and plate, ground strap   with the truss
#   pilot                          out along the axis, then aft, short of where the truss stops
MOUNT_STAGE = "accessories"
MOUNT_TRUSS_MOVE = (-0.70, 0.0, 0.0)
MOUNT_TRUSS_WINDOW = (0.30, 0.62)
MOUNT_RIDES_WITH_TRUSS = (
    "isolator_aft_elastomer_pad_",
    "isolator_aft_plate_",
    "isolator_aft_elastomer_body_",
    "isolator_fwd_elastomer_body_",
    "isolator_fwd_plate_",
    "ground_strap",
    "engine_mount_truss",
)
MOUNT_AXIAL: tuple[tuple[str, float, float, float], ...] = (
    # (label key, metres along the ear axis away from the engine, window); outside in
    ("an7-45a_engine_mount_bolt_", 0.32, 0.06, 0.16),
    ("s1450-7n32-125_snubber_washer_aft_", 0.30, 0.14, 0.22),
    ("spacer_sleeve_", 0.28, 0.20, 0.30),
)
MOUNT_NUT_OFF = (0.012, 0.00, 0.04)     # along the axis toward the engine: clear of the bolt tip
MOUNT_PILOT = (0.12, 0.62, 0.70)        # along the axis, after the truss
MOUNT_PILOT_AWAY = (-0.40, 0.70, 0.85)  # then aft, stopping short of the parked truss


def _ear_for(low: str):
    for ear in D2J_I.DYNAFOCAL_EARS:
        if low.endswith("_" + ear.name):
            return ear
    raise ValueError(f"no dynafocal ear named in {low!r}")


# Once off the bolt, the forward nut and washer go 1 m outboard, beyond where the cylinders and
# crankcase halves stop. (x, outboard, z) in metres. Straight up or down hits the pushrod shrouds,
# sump and crankcase.
MOUNT_NUT_AWAY = (0.0, 1.0, -0.05)
MOUNT_NUT_AWAY_WINDOW = (0.16, 0.30)   # after the bolt has gone: outboard has a component back along the axis


def _plan_mount_part(p: Part, low: str) -> None:
    """Exit path of a `Mount__` part in `MOUNT_STAGE` (see the notes above)."""
    def w(a: float, b: float) -> tuple[float, float]:
        return _window(MOUNT_STAGE, a, b)

    truss = Move(MOUNT_TRUSS_MOVE, *w(*MOUNT_TRUSS_WINDOW))
    if any(k in low for k in MOUNT_RIDES_WITH_TRUSS):
        p.moves.append(truss)
        return
    ear = _ear_for(low)
    aft = tuple(-c for c in ear.axis)            # unit, along the ear axis away from the engine
    if "ms20365-720c_engine_mount_nut_" in low or "nas1149f0732p_washer_fwd_" in low:
        d, a, b = MOUNT_NUT_OFF
        p.moves.append(Move(tuple(d * c for c in ear.axis), *w(a, b)))
        x, out, z = MOUNT_NUT_AWAY
        p.moves.append(Move((x, out * ear.sign_y, z), *w(*MOUNT_NUT_AWAY_WINDOW)))
        return
    for key, dist, a, b in MOUNT_AXIAL:
        if key in low:
            p.moves.append(Move(tuple(dist * c for c in aft), *w(a, b)))
            p.moves.append(truss)
            return
    if "isolator_fwd_elastomer_pilot_" in low:
        d, a, b = MOUNT_PILOT
        p.moves.append(Move(tuple(d * c for c in aft), *w(a, b)))
        dx, a, b = MOUNT_PILOT_AWAY
        p.moves.append(Move((dx, 0, 0), *w(a, b)))
        return
    raise ValueError(f"no exit path for mount part {p.name!r}")


def _nearest_cylinder(x_m: float) -> int:
    return min(I_B1A.CYLINDERS, key=lambda n: abs(I_B1A.CYLINDERS[n].x / 1000.0 - x_m))


def displacement(p: Part, t: float) -> tuple[float, float, float]:
    d = [0.0, 0.0, 0.0]
    for m in p.moves:
        if t <= m.t0:
            continue
        u = 1.0 if t >= m.t1 else _smoothstep((t - m.t0) / (m.t1 - m.t0))
        for i in range(3):
            d[i] += m.vec_m[i] * u
    return d[0], d[1], d[2]


def spin_deg(p: Part, t: float) -> float:
    if p.spin is None:
        return 0.0
    turns, t0, t1 = p.spin
    if t <= t0:
        return 0.0
    u = 1.0 if t >= t1 else _smoothstep((t - t0) / (t1 - t0))
    # A right-hand thread backs out turning CCW seen from its head (from the front, looking aft):
    # a positive angle about +X.
    return 360.0 * turns * u


# --------------------------------------------------------------------------- pose evaluation
CAM_PIVOT = (0.0, 0.0, S_B1A.camshaft_z / 1000.0)
ALT_PIVOT = (0.0, -0.137, -0.130)


def pose(p: Part, t0, r0, theta: float, d, spin: float):
    """Node (translation, rotation) in engine metres for crank angle `theta` (deg from rest)."""
    crank_abs = REST_CRANK_DEG + theta
    if p.kind == "crank":
        q = _q_axis_x(SIGN * theta)
        # Bolts are recentred on their own axis: spin about it first, then turn with the crank.
        r = _qmul(q, _qmul(_q_axis_x(spin), r0)) if spin else _qmul(q, r0)
        tt = _qrot(q, t0)
        return (tt[0] + d[0], tt[1] + d[1], tt[2] + d[2]), r
    if p.kind == "piston":
        _, _, wy0, _ = _crankpin_and_rod_state(p.cyl, REST_CRANK_DEG)
        _, _, wy, _ = _crankpin_and_rod_state(p.cyl, crank_abs)
        return (t0[0] + d[0], t0[1] + (wy - wy0) + d[1], t0[2] + d[2]), r0
    if p.kind == "rod":
        st = I_B1A.CYLINDERS[p.cyl]
        sx = st.x / 1000.0
        py0, pz0, _, a0 = _crankpin_and_rod_state(p.cyl, REST_CRANK_DEG)
        py, pz, _, a = _crankpin_and_rod_state(p.cyl, crank_abs)
        q = _q_axis_x(a - a0)
        rel = (t0[0] - sx, t0[1] - py0, t0[2] - pz0)
        rt = _qrot(q, rel)
        return (sx + rt[0] + d[0], py + rt[1] + d[1], pz + rt[2] + d[2]), _qmul(q, r0)
    if p.kind == "valve":
        # t0, r0 are the CAD pose (rockers, pushrods and valves on the base circle; see valvetrain_motion.py).
        tt, rr = VM.node_motion(*p.valve_train, crank_abs).node(t0, r0)
        return (tt[0] + d[0], tt[1] + d[1], tt[2] + d[2]), rr
    if p.kind == "cam":
        # Half crank speed in the crank's direction (crank -> idler -> cam gear), as the CAD lobes are built.
        q = _q_axis_x(VM.cam_rotation_deg(crank_abs) - VM.cam_rotation_deg(REST_CRANK_DEG))
        return (t0[0] + d[0], t0[1] + d[1], t0[2] + d[2]), _qmul(q, r0)
    if p.kind == "alt":
        q = _q_axis_x(SIGN * 3.0 * theta)
        return (t0[0] + d[0], t0[1] + d[1], t0[2] + d[2]), _qmul(q, r0)
    if p.kind == "gear":
        # Mesh recentred on its shaft (bake()): a pure turn at the gear-train speed keeps every pair in mesh.
        q = _q_axis_x(GEAR_TRAIN.angle(p.gear, theta))
        return (t0[0] + d[0], t0[1] + d[1], t0[2] + d[2]), _qmul(q, r0)
    return (t0[0] + d[0], t0[1] + d[1], t0[2] + d[2]), r0


def _crank_driven(p: Part) -> bool:
    return p.kind != "static"


# --------------------------------------------------------------------------- materials
def _finish(name: str, rgb: tuple[float, float, float]) -> tuple[str, float, float]:
    """(material name, metallic, roughness) for a part: painted, polished, cast or steel."""
    low = name.lower()
    if low.startswith("prop__"):
        if "spinner_dome" in low:
            return "Spinner · polished aluminium", 1.0, 0.16
        if "face_black" in low:
            return "Propeller face · flat black", 0.0, 0.85
        if "tip_stripe" in low:
            return "Propeller tip stripe · white", 0.0, 0.45
        if "camber_gray" in low or "mccauley_propeller" in low:
            return "Propeller · gray enamel", 0.25, 0.5
        if "bulkhead" in low:
            return "Spinner bulkhead · bare aluminium", 0.9, 0.35
        return "Propeller hardware · cadmium steel", 0.9, 0.3
    if low.startswith("cowl__"):
        if "livery_" in low:
            return "Cowling livery · gloss enamel", 0.0, 0.25
        if any(k in low for k in ("upper_cowl", "lower_cowl", "oil_access_door")):
            return "Cowling · gloss white enamel", 0.0, 0.22
        if "lamp" in low:
            return "Landing lamp · glass", 0.0, 0.05
        if "firewall" in low:
            return "Firewall · stainless", 0.8, 0.4
        return "Cowling structure · primed aluminium", 0.3, 0.55
    if low.startswith("baffle__"):
        if "seal" in low:
            return "Baffle seal · silicone", 0.0, 0.8
        return "Baffle · painted aluminium", 0.2, 0.5
    if low.startswith("exhaust__"):
        return "Exhaust · heat-tinted stainless", 0.8, 0.45
    if low.startswith("ducting__"):
        # Clamps first: "S1891-48_Cold_Hose_Clamp" also contains "hose" (#67 review).
        if "ms21919" in low:
            return "Hardware · cushioned clamp", 0.0, 0.7
        if "clamp" in low:
            return "Hardware · stainless clamp", 0.85, 0.35
        if any(k in low for k in ("scat", "hose")):
            return "Ducting · silicone SCAT and neoprene", 0.0, 0.82
        return "Ducting · formed sheet metal", 0.78, 0.42
    if low.startswith("plumbing__"):
        if "ms21919" in low:
            return "Hardware · cushioned clamp", 0.0, 0.7
        if "nas397" in low or "0716136" in low:
            return "Hardware · plated steel", 0.85, 0.35
        if any(k in low for k in ("s2495", "s1495", "cable")):
            return "Plumbing · firesleeve and rubber", 0.0, 0.78
        if any(k in low for k in ("ms20822", "an818")):
            return "Plumbing · anodized AN fitting", 0.85, 0.28
        if "0500118" in low:
            return "Plumbing · bare aluminium tube", 0.88, 0.32
        return "Plumbing · cast aluminium strainer", 0.55, 0.45
    if any(k in low for k in ("bolt", "nut", "washer", "stud", "screw")):
        return "Hardware · plated steel", 0.85, 0.35
    if any(k in low for k in ("crankshaft", "camshaft", "valve", "pushrod", "piston", "conrod", "pin", "gear")):
        return "Machined steel", 0.9, 0.3
    if any(k in low for k in ("harness", "lead", "hose", "seal", "belt", "boot")):
        return "Rubber and braid", 0.0, 0.75
    return "Engine · enamel and castings", 0.35, 0.55


def assign_materials(doc: dict) -> None:
    """Give every node its own finish (metallic/roughness) while keeping its CAD colour."""
    materials = doc.setdefault("materials", [])
    cache: dict[tuple[int, str], int] = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            mid = prim.get("material")
            if mid is None:
                continue
            base = materials[mid].get("pbrMetallicRoughness", {}).get("baseColorFactor", [0.8, 0.8, 0.8, 1])
            fname, metal, rough = _finish(node["name"], tuple(base[:3]))
            key = (mid, fname)
            if key not in cache:
                m = json.loads(json.dumps(materials[mid]))
                m["name"] = fname
                pbr = m.setdefault("pbrMetallicRoughness", {})
                pbr["metallicFactor"] = metal
                pbr["roughnessFactor"] = rough
                cache[key] = len(materials)
                materials.append(m)
            prim["material"] = cache[key]


# --------------------------------------------------------------------------- bake
def write_thumbnail_source(doc: dict, binary: bytearray, out_glb: Path) -> None:
    """Snapshot the assembled pose before adding the zero-scale flow helpers OCCT rejects."""
    # The packer pads its buffer and updates byteLength. Keep both changes local.
    static = {**doc, "buffers": copy.deepcopy(doc["buffers"])}
    static.pop("animations", None)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    path = out_glb.with_name(out_glb.name.removesuffix(".unopt.glb") + ".thumbnail.glb")
    path.write_bytes(_pack_glb(static, binary.copy()))


def bake(source_glb: Path, layers: dict[str, str] | None, out_glb: Path, *,
         thumbnail_source: bool = False) -> tuple[list[Part], dict]:
    doc, binary = _load_glb(source_glb)
    binary = _merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]

    scene_roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    q_root, t_root = (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0)
    if len(scene_roots) == 1 and "mesh" not in nodes[scene_roots[0]] and nodes[scene_roots[0]].get("children"):
        root = nodes[scene_roots[0]]
        q_root = tuple(root.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        t_root = tuple(root.get("translation", [0.0, 0.0, 0.0]))

    def to_gltf_t(t):
        rt = _qrot(q_root, t)
        return (t_root[0] + rt[0], t_root[1] + rt[1], t_root[2] + rt[2])

    def to_gltf_r(r):
        return _qmul(q_root, r)

    parts: list[Part] = []
    missing = []
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        name = node["name"]
        layer = layers.get(name) if layers else layer_of(name)
        if layer is None:
            missing.append(name)
            continue
        lo, hi = _node_world_bbox_m(doc, node)
        c = tuple(0.5 * (lo[i] + hi[i]) for i in range(3))
        p = Part(old_idx, name, layer, c)
        plan_part(p)
        parts.append(p)
    if missing:
        raise ValueError(f"{len(missing)} GLB nodes have no layer, e.g. {missing[:5]}")
    names = [p.name for p in parts]
    if len(set(names)) != len(names):
        raise ValueError("duplicate node names in the GLB")

    # Bolts spin about their own axis while they unthread: put each node origin on that axis.
    # The camshaft and alternator rotor turn about their own axes: same treatment.
    for p in parts:
        if p.name == "MZ_6222_sliding_pinion_study":
            from scripts.starter_motion import pivot_m as starter_pivot
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, starter_pivot())
        elif p.spin is not None:
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, (0.0, p.center_m[1], p.center_m[2]))
        elif p.kind == "cam":
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, CAM_PIVOT)
        elif p.kind == "alt":
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, ALT_PIVOT)
        elif p.kind == "gear":
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, pivot_m(p.gear))

    def track(p: Part, times: list[float], theta_of, disp_of, spin_of):
        node = nodes[p.old_idx]
        t0 = tuple(node.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        trans, rots = [], []
        for t in times:
            tt, rr = pose(p, t0, r0, theta_of(t), disp_of(t), spin_of(t))
            trans.extend(to_gltf_t(tt))
            rots.extend(to_gltf_r(rr))
        return trans, rots

    def times_for(p: Part, duration: float, spin_spans, reverse: bool) -> list[float]:
        ts = {0.0, duration}
        if _crank_driven(p):
            ts.update(spin_sample_times(duration, spin_spans))
        for m in p.moves:
            a, b = (duration - m.t1, duration - m.t0) if reverse else (m.t0, m.t1)
            ts.update(a + (b - a) * k / MOVE_SAMPLES for k in range(MOVE_SAMPLES + 1))
        if p.spin is not None:
            _, a, b = p.spin
            if reverse:
                a, b = duration - b, duration - a
            n = int((b - a) * SAMPLE_HZ * 2) + 2
            ts.update(a + (b - a) * k / n for k in range(n + 1))
        return sorted(ts)

    # Clip 1: operating cycle, installed.
    op_tracks = []
    op_times = [OP_DURATION * k / 96 for k in range(97)]
    for p in parts:
        if not _crank_driven(p):
            continue
        trans, rots = track(p, op_times, lambda t: 720.0 * t / OP_DURATION, lambda t: (0, 0, 0), lambda t: 0.0)
        op_tracks.append((p.old_idx, "translation", op_times, trans))
        op_tracks.append((p.old_idx, "rotation", op_times, rots))

    # Clips 2 and 3: layered teardown and the way back.
    T = EXPLODED_DURATION
    spans = [RUN_SPAN, SOLO_SPAN]
    rev_spans = [(T - b, T - a) for a, b in spans]
    exp_tracks, re_tracks = [], []
    for p in parts:
        if not p.moves and not _crank_driven(p):
            continue
        ts = times_for(p, T, spans, reverse=False)
        trans, rots = track(p, ts, crank_angle_exploded, lambda t, p=p: displacement(p, t), lambda t, p=p: spin_deg(p, t))
        exp_tracks.append((p.old_idx, "translation", ts, trans))
        if _crank_driven(p) or p.spin is not None:
            exp_tracks.append((p.old_idx, "rotation", ts, rots))
        tr = times_for(p, T, rev_spans, reverse=True)
        trans, rots = track(
            p, tr, crank_angle_reassembly,
            lambda t, p=p: displacement(p, T - t), lambda t, p=p: spin_deg(p, T - t),
        )
        re_tracks.append((p.old_idx, "translation", tr, trans))
        if _crank_driven(p) or p.spin is not None:
            re_tracks.append((p.old_idx, "rotation", tr, rots))

    # Flatten: every part a direct scene child in glTF (Y-up) space.
    index = {p.old_idx: i for i, p in enumerate(parts)}
    new_nodes = []
    for p in parts:
        n = copy.deepcopy(nodes[p.old_idx])
        t0 = tuple(n.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(n.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        if p.kind == "valve":
            # Rest the valve train at the rest crank angle, as every clip starts and ends there.
            t0, r0 = pose(p, t0, r0, 0.0, (0.0, 0.0, 0.0), 0.0)
        n["translation"] = list(to_gltf_t(t0))
        n["rotation"] = list(to_gltf_r(r0))
        n.pop("children", None)
        n["extras"] = {**(n.get("extras") or {}), "cad_part_id": p.name, "layer": p.layer}
        new_nodes.append(n)
    doc["nodes"] = new_nodes
    doc["scenes"] = [{"name": "C172P_17274010_Installation_Story", "nodes": list(range(len(new_nodes)))}]
    doc["scene"] = 0
    doc["animations"] = []
    assign_materials(doc)

    if thumbnail_source:
        write_thumbnail_source(doc, binary, out_glb)

    def remap(tracks):
        return [(index[i], path, ts, vals) for i, path, ts, vals in tracks]

    anim = GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", remap(op_tracks))
    anim.add_clip("exploded", remap(exp_tracks))
    anim.add_clip("reassembly", remap(re_tracks))
    from scripts.bake_web_motion import Bake
    from scripts.web_system_flows import (
        SystemFlowBuilder, c172p_controls_routes, c172p_cooling_routes, c172p_environmental_routes,
        c172p_exhaust_routes, c172p_fire_protection_routes, c172p_four_stroke_routes,
        c172p_fuel_routes, c172p_ignition_routes, c172p_induction_routes, c172p_oil_routes,
        c172p_propeller_routes, c172p_spark_times, c172p_valve_train_routes, c172p_valve_windows,
    )
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_COWLING, C172P_PROPELLER
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_flow_centerlines import (
        controls_flow_centerlines, environmental_flow_centerlines, exhaust_flow_centerlines,
        fuel_flow_anchors, fuel_flow_centerlines, ignition_flow_centerlines, oil_flow_centerlines,
    )

    flow_bake = Bake.for_existing_document(doc, binary, [
        {"id": p.name, "group": p.layer} for p in parts
    ])
    flows = SystemFlowBuilder(flow_bake)
    # A six-second installed operating clip uses the same 720 degree cycle.
    # Resample its time axis to the eight-second teaching flow convention.
    flow_op = [(i, path, [t * 8.0 / OP_DURATION for t in ts],
                list(zip(*[iter(vals)] * (4 if path == "rotation" else 3))), "LINEAR")
               for i, path, ts, vals in remap(op_tracks)]
    flows.build_starting_and_charging(flow_op, ring_deg=SIGN * REST_CRANK_DEG)
    flows.build_cooling(c172p_cooling_routes(flow_bake))
    flows.build_routed_flow(c172p_oil_routes(flow_bake, oil_flow_centerlines()))
    fuel_lines = fuel_flow_centerlines()
    fuel_anchors = fuel_flow_anchors()
    flows.build_routed_flow(c172p_fuel_routes(flow_bake, fuel_lines, fuel_anchors))
    # The ignition clip runs on the operating cycle (crank, pistons, valves), so each spark lands at its cylinder's
    # firing top centre less the advance.
    flows.build_routed_flow(c172p_ignition_routes(flow_bake, ignition_flow_centerlines(),
                                                  c172p_spark_times(REST_CRANK_DEG), flow_op))
    # Valve open windows from the exact CAD cam-lobe lift schedules drive exhaust, induction, 4-stroke and valvetrain.
    intake_valve_t = c172p_valve_windows(lambda cyl, deg: VM.valve_pose(cyl, "intake", deg).valve_lift,
                                         REST_CRANK_DEG)
    exhaust_valve_t = c172p_valve_windows(lambda cyl, deg: VM.valve_pose(cyl, "exhaust", deg).valve_lift,
                                          REST_CRANK_DEG)
    flows.build_routed_flow(c172p_exhaust_routes(flow_bake, exhaust_flow_centerlines(), exhaust_valve_t, flow_op))
    flows.build_routed_flow(c172p_induction_routes(flow_bake, fuel_lines, fuel_anchors, intake_valve_t, flow_op))
    flows.build_routed_flow(c172p_four_stroke_routes(flow_bake, REST_CRANK_DEG, intake_valve_t, exhaust_valve_t, flow_op))
    flows.build_routed_flow(c172p_valve_train_routes(flow_bake, REST_CRANK_DEG, intake_valve_t, exhaust_valve_t, flow_op))
    # The propeller clip: the crank's power strokes turn the propeller (the operating tracks) and its slipstream.
    flows.build_routed_flow(c172p_propeller_routes(
        flow_bake, REST_CRANK_DEG, C172P_PROPELLER["prop_diameter"].value / 2.0,
        C172P_COWLING["firewall_x"].value, SIGN, flow_op))
    # Wave 2 airframe-interface systems (completes all 14 canonical FAA systems).
    flows.build_routed_flow(c172p_environmental_routes(flow_bake, environmental_flow_centerlines()))
    flows.build_routed_flow(c172p_controls_routes(flow_bake, controls_flow_centerlines(), flow_op))
    flows.build_routed_flow(c172p_fire_protection_routes(flow_bake))
    flows.finalize_systems()
    flows.validate_flow_quality()
    doc["scenes"][0].setdefault("extras", {})["study"] = {
        "systems": flows.systems, "motions": flow_bake.motions,
    }
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    out_glb.write_bytes(_pack_glb(doc, binary))

    story = {
        "system_motions": flow_bake.motions,
        "systems": flows.systems,
        "rest_crank_deg": REST_CRANK_DEG,
        "exploded_duration_s": T,
        "stages": [{"id": s, "t0": a, "t1": b, "label": lbl} for s, a, b, lbl in STAGES],
        "parts": {p.name: {"layer": p.layer, "kind": p.kind, "moves": [[*m.vec_m, m.t0, m.t1] for m in p.moves]} for p in parts},
    }
    print(f"Baked {out_glb.name}: {len(parts)} parts, tracks op={len(op_tracks)} exp={len(exp_tracks)} re={len(re_tracks)}, "
          f"{out_glb.stat().st_size / 1e6:.1f} MB")
    return parts, story


# --------------------------------------------------------------------------- contract
LAYER_LABELS = {
    "cowling": "Cowling (Fig. 67A) with firewall",
    "baffles": "Baffles (Fig. 71B) and 8406R oil cooler",
    "intake_exhaust": "Intake (airbox, filter, carburetor, runners) and exhaust",
    "harness_tubing": "Ignition harness, spark plugs and tubing",
    "accessories": "Accessories (magnetos, alternator, starter, oil filter)",
    "cylinders": "Cylinder assemblies, pistons and rods",
    "crankcase": "Crankcase, camshaft, sump and accessory housing",
    "crankshaft_propeller": "Crankshaft, starter ring gear, propeller and spinner",
}


def build_contract(parts: list[Part], glb: Path, story: dict | None = None) -> dict:
    def stages(reverse: bool):
        out = []
        for sid, a, b, label in STAGES:
            if reverse:
                prog = round(100 * (EXPLODED_DURATION - b) / EXPLODED_DURATION)
            else:
                prog = round(100 * a / EXPLODED_DURATION)
            out.append({"progress": prog, "label": label, "note": f"Stage '{sid}', {a:.1f}-{b:.1f} s of the teardown."})
        return sorted(out, key=lambda s: s["progress"])

    from core.system_membership import enrich_contract

    return enrich_contract({
        "schema": "4212.animated-study/v1",
        "model": "c172p-17274010-installation-story",
        "scope": (
            f"Cessna 172P (serial 17274010) firewall-forward installation, {len(parts)} labelled solids: "
            "Lycoming O-320-D2J with its moving parts, McCauley 1C160/DTM7557 propeller and 0550320 "
            "spinner, Fig. 67A cowling, 0553006-207 firewall, 0551023-1 Type 1 mount with J-9613-49 "
            "isolators, 24 V battery bay, Fig. 71B baffles with 8406R oil cooler, airbox, filter, "
            "Fig. 70 1754001 end-entry exhaust and 0554001-9 shroud, Fig. 74 SCAT ducts and 0753011-1 "
            "valve box, -8 oil cooler hoses, breather, 0756005-8 fuel strainer and engine controls. "
            "The exploded clip takes it apart layer by layer down to the crankshaft and propeller, "
            "then takes the propeller off; reassembly puts it back."
        ),
        "reference": (
            "Cessna P696-12 IPC Figs. 64, 67A, 68C, 70, 71B, 74, 87A, 88; Cessna D2065-3-13 Secs. 11, "
            "13 and 14; Lycoming SI-1098Q; FAA TCDS P-910. Paint and decals are illustrative (see c172p_livery.py)."
        ),
        "groups": [{"id": k, "label": v} for k, v in LAYER_LABELS.items()],
        "parts": [{"id": p.name, "label": p.name.replace("__", " · ").replace("_", " "), "group": p.layer} for p in parts],
        "motions": [
            {"id": "operating-cycle", "label": "Operating mechanism", "loop": True, "loopable": True, "degrees": 720,
             "stages": [{"progress": 0, "label": "Installed and running",
                         "note": "Two crank revolutions: propeller, spinner and crankshaft turn; pistons, rods, valves, camshaft, timing gears and alternator follow."}]},
            {"id": "exploded", "label": "Exploded overview", "loop": False, "stages": stages(False)},
            {"id": "reassembly", "label": "Reassembly overview", "loop": False, "stages": stages(True)},
        ] + (story or {}).get("system_motions", []),
        "systems": (story or {}).get("systems", []),
        "asset_sha256": _sha256(glb),
    })


# --------------------------------------------------------------------------- main
def _engine_parts_cached(cache: Path | None):
    """standalone_o320_d2j_parts(crank_deg=REST), kept as BREP files in `cache` between runs."""
    import build123d as bd

    from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_o320_d2j_parts

    index = cache / "index.json" if cache else None
    if index is not None and index.exists():
        rows = json.loads(index.read_text())
        parts = []
        for row in rows:
            shape = bd.import_brep(str(cache / row["file"]))
            shape.label = row["label"]
            shape.color = bd.Color(*row["rgba"])
            parts.append(shape)
        print(f"Loaded {len(parts)} cached engine parts from {cache}", flush=True)
        return parts
    parts = standalone_o320_d2j_parts(include_crankcase_hardware=False, crank_deg=REST_CRANK_DEG)
    if cache is not None:
        cache.mkdir(parents=True, exist_ok=True)
        rows = []
        for i, p in enumerate(parts):
            name = f"{i:04d}.brep"
            bd.export_brep(p, str(cache / name))
            rgba = tuple(p.color) if p.color is not None else (0.7, 0.7, 0.7, 1.0)
            rows.append({"file": name, "label": p.label, "rgba": list(rgba)})
        index.write_text(json.dumps(rows) + "\n", encoding="utf-8")
        print(f"Cached {len(parts)} engine parts in {cache}", flush=True)
    return parts


def build_source(out: Path, name: str, engine_cache: Path | None = None) -> Path:
    import build123d as bd

    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

    print("Building the C172P installation (engine, propeller, cowling, baffles, induction, exhaust)...", flush=True)
    lps = installation_parts(engine_parts=_engine_parts_cached(engine_cache))
    layers = {lp.solid.label: lp.layer for lp in lps}
    (out / f"{name}.layers.json").write_text(json.dumps(layers, indent=1) + "\n", encoding="utf-8")
    raw = out / f"{name}.raw.glb"
    compound = bd.Compound(label="Cessna_172P_17274010_Installation", children=[lp.solid for lp in lps])
    bd.export_gltf(compound, str(raw), binary=True, linear_deflection=0.3, angular_deflection=0.25)
    print(f"Exported {raw.name}: {len(lps)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    return raw


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--source", type=Path, help="static installation GLB already exported")
    ap.add_argument("--layers", type=Path, help="optional layers JSON overriding c172p_installation.layer_of")
    ap.add_argument("--name", default="c172p-17274010-installation-story")
    ap.add_argument("--thumbnail-source", action="store_true", help="also write the assembled GLB for OCCT")
    ap.add_argument("--no-optimize", action="store_true")
    ap.add_argument("--engine-cache", type=Path, help="directory to keep the built engine in (BREP) between runs")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if args.source:
        raw = args.source
    else:
        raw = build_source(args.out, args.name, args.engine_cache)
    # Layers are a function of the label (c172p_installation.layer_of); a layers file written
    # with the source GLB overrides it only when given explicitly.
    layers = json.loads(Path(args.layers).read_text()) if args.layers else None

    unopt = args.out / f"{args.name}.unopt.glb"
    parts, story = bake(raw, layers, unopt, thumbnail_source=args.thumbnail_source)
    (args.out / f"{args.name}.story.json").write_text(json.dumps(story, indent=1) + "\n", encoding="utf-8")
    if args.no_optimize:
        return 0

    from scripts.export_web import load_budget, optimize, summary as opt_summary
    from scripts.verify_4212_export import verify as verify_4212

    report = optimize(unopt, args.out, args.name, load_budget())
    print(opt_summary(args.name, report))
    opt_glb = Path(report["glb_path"])
    insp = subprocess.run(
        ["node", str(ROOT / "tools" / "web-export" / "inspect_motion.mjs"), str(opt_glb)],
        cwd=ROOT / "tools" / "web-export", capture_output=True, text=True, check=True,
    )
    motion = json.loads(insp.stdout)
    (args.out / f"{args.name}.motion.json").write_text(json.dumps(motion, indent=2) + "\n", encoding="utf-8")
    for clip in motion["animations"]:
        max_tr = max((q["translation_mm"] for q in clip["parts"]), default=0.0)
        max_rot = max((q["rotation_deg"] for q in clip["parts"]), default=0.0)
        print(f"  clip {clip['name']!r}: {clip['duration_s']} s, {len(clip['parts'])} moving parts, "
              f"max {max_tr:.0f} mm, {max_rot:.0f} deg")
    contract = build_contract(parts, opt_glb, story)
    cpath = args.out / f"{args.name}-contract.json"
    cpath.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    vrep = verify_4212(opt_glb, cpath)
    (args.out / f"{args.name}.verify4212.json").write_text(json.dumps(vrep, indent=2) + "\n", encoding="utf-8")
    print("verify_4212_export errors:", vrep["errors"])
    if report["budget_violations"]:
        print("BUDGET VIOLATION:", report["budget_violations"])
        return 1
    return 1 if vrep["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
