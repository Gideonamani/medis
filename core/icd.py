"""Interface control documents (ICDs): a part's published interfaces as plain JSON.

An ICD lists a part's ports, surface anchors and envelopes in the part's own coordinates, with no geometry kernel
involved. Writing one per part (and committing it) makes interface changes reviewable: `diff_icd(old, new)` names
every port, anchor or envelope that changed, which tells a reviewer which consumers a redesign reaches.

`SCHEMA` is a JSON Schema (draft 2020-12) for the `medis.icd/v1` format; `python -m core.icd --schema` prints it for
other tools. `validate()` checks a document against it with no third-party package.
"""

from __future__ import annotations

import json
import math
import re
import sys
from typing import Any

from core.ports import BoltPattern, Envelope, Frame, Port, PORT_KINDS, ENVELOPE_PURPOSES, SurfaceAnchor, angle_deg, norm, sub

SCHEMA_ID = "medis.icd/v1"

_VEC3 = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
_VEC2 = {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}
_NAME = {"type": "string", "minLength": 1, "pattern": r"^[A-Za-z0-9_.\-]+$"}
_FRAME = {
    "type": "object",
    "required": ["origin", "z_axis", "x_axis"],
    "additionalProperties": False,
    "properties": {"origin": _VEC3, "z_axis": _VEC3, "x_axis": _VEC3},
}

SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "urn:medis:icd:v1",
    "title": "MEDIS interface control document",
    "description": "A part's ports, surface anchors and envelopes in its own frame (+X forward, +Y port, +Z up, mm).",
    "type": "object",
    "required": ["schema", "part", "ports"],
    "additionalProperties": False,
    "properties": {
        "schema": {"const": SCHEMA_ID},
        "part": {
            "type": "object",
            "required": ["name"],
            "additionalProperties": False,
            "properties": {
                "name": _NAME,
                "part_number": {"type": "string"},
                "revision": {"type": "string"},
            },
        },
        "units": {"const": "mm"},
        "ports": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "kind", "frame"],
                "additionalProperties": False,
                "properties": {
                    "name": _NAME,
                    "kind": {"enum": list(PORT_KINDS)},
                    "frame": _FRAME,
                    "size": {"type": "number", "minimum": 0},
                    "bolts": {
                        "type": "object",
                        "required": ["holes", "hole_d"],
                        "additionalProperties": False,
                        "properties": {
                            "holes": {"type": "array", "items": _VEC2, "minItems": 1},
                            "hole_d": {"type": "number", "minimum": 0},
                            "thread": {"type": "string"},
                        },
                    },
                    "standard": {"type": "string"},
                    "source": {"type": "string"},
                },
            },
        },
        "anchors": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "point", "normal"],
                "additionalProperties": False,
                "properties": {"name": _NAME, "point": _VEC3, "normal": _VEC3, "source": {"type": "string"}},
            },
        },
        "envelopes": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "purpose", "frame", "lo", "hi"],
                "additionalProperties": False,
                "properties": {
                    "name": _NAME,
                    "purpose": {"enum": list(ENVELOPE_PURPOSES)},
                    "frame": _FRAME,
                    "lo": _VEC3,
                    "hi": _VEC3,
                },
            },
        },
    },
}


# --- a small validator for the subset of JSON Schema that SCHEMA uses -----------------------------------------------

_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "number": (int, float),
}


def _check(value: Any, schema: dict, path: str, errors: list[str]) -> None:
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: expected {schema['const']!r}")
        return
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']}")
        return
    t = schema.get("type")
    if t:
        ok = isinstance(value, _TYPES[t]) and not (t == "number" and isinstance(value, bool))
        if t == "number" and ok and not math.isfinite(value):
            ok = False
        if not ok:
            errors.append(f"{path}: expected {t}")
            return
    if isinstance(value, dict):
        for key in schema.get("required", ()):
            if key not in value:
                errors.append(f"{path}: missing {key!r}")
        props = schema.get("properties", {})
        for key, sub_value in value.items():
            if key in props:
                _check(sub_value, props[key], f"{path}.{key}", errors)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected {key!r}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: needs at least {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: allows at most {schema['maxItems']} items")
        if "items" in schema:
            for i, item in enumerate(value):
                _check(item, schema["items"], f"{path}[{i}]", errors)
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: is empty")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: {value!r} does not match {schema['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool) and "minimum" in schema:
        if value < schema["minimum"]:
            errors.append(f"{path}: below {schema['minimum']}")


def validate(doc: Any) -> list[str]:
    """Problems with `doc` as a medis.icd/v1 document; empty when it is valid."""
    errors: list[str] = []
    _check(doc, SCHEMA, "$", errors)
    if not errors:
        for section in ("ports", "anchors", "envelopes"):
            names = [item["name"] for item in doc.get(section, [])]
            dupes = sorted({n for n in names if names.count(n) > 1})
            if dupes:
                errors.append(f"$.{section}: duplicate names {dupes}")
            for i, item in enumerate(doc.get(section, [])):
                try:
                    if section == "anchors":
                        SurfaceAnchor.from_dict(item).frame()
                    elif section == "envelopes":
                        Envelope.from_dict(item)
                    else:
                        Frame.from_dict(item["frame"])
                except ValueError as exc:
                    errors.append(f"{section}[{i}]: {exc}")
    return errors


# --- reading and writing --------------------------------------------------------------------------------------------

def _round(obj: Any, places: int) -> Any:
    if isinstance(obj, float):
        r = round(obj, places)
        return 0.0 if r == 0 else r  # no "-0.0" churn in committed files
    if isinstance(obj, list):
        return [_round(x, places) for x in obj]
    if isinstance(obj, dict):
        return {k: _round(v, places) for k, v in obj.items()}
    return obj


def part_icd(part: Any, places: int = 6) -> dict:
    """The ICD of a core.part.Part, in the part's own coordinates, sorted by name so diffs stay small."""
    head: dict = {"name": part.name}
    if part.part_number:
        head["part_number"] = part.part_number
    if part.revision:
        head["revision"] = part.revision
    doc: dict = {"schema": SCHEMA_ID, "part": head, "units": "mm",
                 "ports": [part.ports[k].to_dict() for k in sorted(part.ports)]}
    if part.anchors:
        doc["anchors"] = [part.anchors[k].to_dict() for k in sorted(part.anchors)]
    if part.envelopes:
        doc["envelopes"] = [part.envelopes[k].to_dict() for k in sorted(part.envelopes)]
    return _round(doc, places)


def dumps(doc: dict) -> str:
    return json.dumps(doc, indent=2, sort_keys=False) + "\n"


def ports_from_icd(doc: dict) -> dict[str, Port]:
    problems = validate(doc)
    if problems:
        raise ValueError("invalid ICD: " + "; ".join(problems))
    return {p["name"]: Port.from_dict(p) for p in doc["ports"]}


def part_from_icd(doc: dict):
    """An interface-only Part (no solids) from an ICD: enough to attach other parts to it."""
    from core.part import Part

    ports = ports_from_icd(doc)
    return Part.build(
        doc["part"]["name"],
        ports=ports.values(),
        anchors=[SurfaceAnchor.from_dict(a) for a in doc.get("anchors", [])],
        envelopes=[Envelope.from_dict(e) for e in doc.get("envelopes", [])],
        part_number=doc["part"].get("part_number", ""),
        revision=doc["part"].get("revision", ""),
    )


# --- change impact --------------------------------------------------------------------------------------------------

def diff_icd(old: dict, new: dict, tol_mm: float = 1e-3, tol_deg: float = 1e-3) -> dict[str, list]:
    """What changed between two ICDs of the same part.

    Returns {"added": [names], "removed": [names], "moved": [(name, offset_mm, angle_deg)], "changed": [(name, fields)]}.
    "moved" means the port's frame changed; "changed" means its kind, size, bolt pattern or standard did.
    """
    a = {p["name"]: p for p in old.get("ports", [])}
    b = {p["name"]: p for p in new.get("ports", [])}
    moved: list = []
    changed: list = []
    for name in sorted(a.keys() & b.keys()):
        fa, fb = Frame.from_dict(a[name]["frame"]), Frame.from_dict(b[name]["frame"])
        off = norm(sub(fa.origin, fb.origin))
        ang = max(angle_deg(fa.z_axis, fb.z_axis), angle_deg(fa.x_axis, fb.x_axis))  # type: ignore[arg-type]
        if off > tol_mm or ang > tol_deg:
            moved.append((name, round(off, 4), round(ang, 4)))
        fields = [k for k in ("kind", "size", "standard") if a[name].get(k) != b[name].get(k)]
        ba, bb = a[name].get("bolts"), b[name].get("bolts")
        if (ba is None) != (bb is None):
            fields.append("bolts")
        elif ba is not None:
            pa, pb = BoltPattern.from_dict(ba), BoltPattern.from_dict(bb)
            if (len(pa.holes) != len(pb.holes) or abs(pa.hole_d - pb.hole_d) > tol_mm or pa.thread != pb.thread
                    or any(math.dist(h, k) > tol_mm for h, k in zip(pa.holes, pb.holes))):
                fields.append("bolts")
        if fields:
            changed.append((name, fields))
    added = sorted(b.keys() - a.keys())
    removed = sorted(a.keys() - b.keys())
    # Qualify non-port names because the three namespaces may overlap.
    for section, prefix in (("anchors", "anchor"), ("envelopes", "envelope")):
        before = {v["name"]: v for v in old.get(section, [])}
        after = {v["name"]: v for v in new.get(section, [])}
        added.extend(f"{prefix}:{n}" for n in sorted(after.keys() - before.keys()))
        removed.extend(f"{prefix}:{n}" for n in sorted(before.keys() - after.keys()))
        for name in sorted(before.keys() & after.keys()):
            left, right = before[name], after[name]
            label = f"{prefix}:{name}"
            if section == "anchors":
                off = math.dist(left["point"], right["point"])
                ang = angle_deg(left["normal"], right["normal"])
            else:
                fa, fb = Frame.from_dict(left["frame"]), Frame.from_dict(right["frame"])
                off = math.dist(fa.origin, fb.origin)
                ang = max(angle_deg(fa.z_axis, fb.z_axis), angle_deg(fa.x_axis, fb.x_axis))
                fields = [k for k in ("lo", "hi") if math.dist(left[k], right[k]) > tol_mm]
                if left["purpose"] != right["purpose"]:
                    fields.append("purpose")
                if fields:
                    changed.append((label, fields))
            if off > tol_mm or ang > tol_deg:
                moved.append((label, round(off, 4), round(ang, 4)))
    return {"added": added, "removed": removed, "moved": moved, "changed": changed}


def impact_summary(diff: dict[str, list]) -> str:
    """One line per change, for a PR comment or a CI log."""
    lines = [f"removed {n}" for n in diff["removed"]] + [f"added {n}" for n in diff["added"]]
    lines += [f"moved {n}: {o} mm, {a} deg" for n, o, a in diff["moved"]]
    lines += [f"changed {n}: {', '.join(f)}" for n, f in diff["changed"]]
    return "\n".join(lines) or "no interface changes"


def main(argv: list[str]) -> int:
    if argv[1:] == ["--schema"]:
        sys.stdout.write(json.dumps(SCHEMA, indent=2) + "\n")
        return 0
    if len(argv) == 3 and argv[1] == "--validate":
        with open(argv[2], encoding="utf-8") as fh:
            problems = validate(json.load(fh))
        print("\n".join(problems) or "valid")
        return 1 if problems else 0
    if len(argv) == 4 and argv[1] == "--diff":
        with open(argv[2], encoding="utf-8") as fa, open(argv[3], encoding="utf-8") as fb:
            print(impact_summary(diff_icd(json.load(fa), json.load(fb))))
        return 0
    print("usage: python -m core.icd --schema | --validate ICD.json | --diff OLD.json NEW.json", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
