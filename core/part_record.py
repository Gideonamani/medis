"""Part records (`*.part.json`): a part's identity, version and interface fingerprint, plus what it requires.

A part record sits next to the code that builds the part. It answers the questions a maintainer, a student or another
model asks before reusing the part: what is it (part number, ATA chapter), which engines or airframes it applies to
(effectivity), which version is this, and what does it bolt to (requires).

Versions are semantic, and the rule is about interfaces, not looks:

* **major**: a published port, anchor or envelope moved, turned, changed its bolts or size, was renamed or removed;
* **minor**: a new port, anchor or envelope was added (nobody reads it yet), or geometry changed inside the interfaces;
* **patch**: colour, label, documentation.

The record keeps one short hash per published interface (`interfaces`) and one over all of them (`interface_hash`),
computed from the part's ICD (`core.icd`). Comparing the per-interface hashes tells an addition (minor) from a change
or removal (major). A record whose part publishes ports names the builder (`"source": "package.module:function"`,
returning a `core.part.Part`); `scripts/check_part_versions.py` rebuilds the ICD, compares the hashes and enforces the
rule. A consumer declares `"requires": {"<record name>": "^1"}`; when a part's major goes up, every consumer whose range
no longer matches is listed so it gets a look.

Plain Python, no CAD runtime: it runs in the fast checks.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

SCHEMA_ID = "medis.part/v1"
SUFFIX = ".part.json"
HASH_PLACES = 3  # 0.001 mm and 0.001 of a unit vector: below any real design change, above float noise

_NAME = re.compile(r"^[a-z0-9][a-z0-9_.\-]*$")
_SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
_ATA = re.compile(r"^\d{2}(-\d{2}){0,2}$")
_SOURCE = re.compile(r"^[A-Za-z_][\w.]*:[A-Za-z_]\w*$")
_HASH = re.compile(r"^sha256:[0-9a-f]{16}$")

KEYS = {"schema", "name", "title", "part_number", "version", "ata", "effectivity", "source", "interface_hash",
        "interfaces", "history", "requires", "consumes", "notes"}
_ITEM = re.compile(r"^(port|anchor|envelope):[A-Za-z0-9_.\-]+$")
REQUIRED = ("schema", "name", "title", "version", "ata", "effectivity")


# ---------------------------------------------------------------------------------------------------- versions


def parse_version(text: str) -> tuple[int, int, int]:
    m = _SEMVER.match(text or "")
    if not m:
        raise ValueError(f"not a version (MAJOR.MINOR.PATCH): {text!r}")
    return int(m[1]), int(m[2]), int(m[3])


def _partial(text: str) -> tuple[tuple[int, ...], int]:
    """'1' -> ((1,0,0), 1), '1.2' -> ((1,2,0), 2), '1.2.3' -> ((1,2,3), 3)."""
    bits = text.split(".")
    if not 1 <= len(bits) <= 3 or not all(b.isdigit() for b in bits):
        raise ValueError(f"not a version: {text!r}")
    nums = [int(b) for b in bits]
    return tuple(nums + [0] * (3 - len(nums))), len(nums)


def _bounds(term: str) -> list[tuple[str, tuple[int, int, int]]]:
    if term.startswith("^"):
        low, given = _partial(term[1:])
        if low[0] > 0 or given == 1:
            high = (low[0] + 1, 0, 0)
        elif low[1] > 0 or given == 2:
            high = (0, low[1] + 1, 0)
        else:
            high = (0, 0, low[2] + 1)
        return [(">=", low), ("<", high)]
    if term.startswith("~"):
        low, given = _partial(term[1:])
        high = (low[0] + 1, 0, 0) if given == 1 else (low[0], low[1] + 1, 0)
        return [(">=", low), ("<", high)]
    for op in (">=", "<=", ">", "<", "="):
        if term.startswith(op):
            return [(op, _partial(term[len(op):])[0])]
    low, given = _partial(term)
    if given == 3:
        return [("=", low)]
    return _bounds("~" + term) if given == 2 else _bounds("^" + term)


def satisfies(version: str, spec: str) -> bool:
    """npm-style ranges: '^1', '^1.2', '~1.2.3', '1.2.3', '>=1.0.0 <2', or several joined with '||'."""
    v = parse_version(version)
    ops = {">=": v.__ge__, "<=": v.__le__, ">": v.__gt__, "<": v.__lt__, "=": v.__eq__}
    for alternative in spec.split("||"):
        terms = alternative.split()
        if terms and all(ops[op](bound) for term in terms for op, bound in _bounds(term)):
            return True
    return False


def valid_range(spec: str) -> bool:
    try:
        return all(alt.split() and [_bounds(t) for t in alt.split()] for alt in spec.split("||"))
    except ValueError:
        return False


# ---------------------------------------------------------------------------------------------------- hashing


def _round(value: Any, places: int) -> Any:
    if isinstance(value, float):
        r = round(value, places)
        return 0.0 if r == 0 else r
    if isinstance(value, list):
        return [_round(v, places) for v in value]
    if isinstance(value, dict):
        return {k: _round(v, places) for k, v in value.items()}
    return value


def _short(obj: Any) -> str:
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()[:16]


def interface_map(icd: dict) -> dict[str, str]:
    """One short hash per published interface, keyed 'port:<name>', 'anchor:<name>' or 'envelope:<name>'.

    Positions are rounded to 0.001; the evidence note (`source`) is documentation and is left out.
    """
    out = {}
    for key, kind in (("ports", "port"), ("anchors", "anchor"), ("envelopes", "envelope")):
        for item in icd.get(key, []):
            body = {k: v for k, v in _round(item, HASH_PLACES).items() if k != "source"}
            out[f"{kind}:{item['name']}"] = _short(body)
    return dict(sorted(out.items()))


def interface_hash(icd: dict) -> str:
    """A short fingerprint over all of an ICD's interfaces; the part header (number, revision) is left out."""
    return _short(interface_map(icd))


def classify(old: dict[str, str], new: dict[str, str]) -> tuple[str, list[str], list[str]]:
    """('none' | 'added' | 'breaking', names added, names changed or removed) between two interface maps."""
    added = sorted(set(new) - set(old))
    broken = sorted(k for k in old if new.get(k) != old[k])
    return ("breaking" if broken else "added" if added else "none"), added, broken


def required_bump(change: str, version: str) -> str:
    """The lowest version that a change needs, from `version`."""
    major, minor, _ = parse_version(version)
    if change == "breaking":
        return f"{major + 1}.0.0"
    if change == "added":
        return f"{major}.{minor + 1}.0"
    return version


# ---------------------------------------------------------------------------------------------------- records


@dataclass
class PartRecord:
    path: Path
    data: dict = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.data.get("name", "")

    @property
    def version(self) -> str:
        return self.data.get("version", "")

    @property
    def requires(self) -> dict[str, str]:
        req = self.data.get("requires", {})
        return dict(req) if isinstance(req, dict) else {}

    @property
    def source(self) -> str:
        return self.data.get("source", "")

    def build(self):
        module, func = self.source.split(":")
        return getattr(importlib.import_module(module), func)()

    def computed(self) -> tuple[str, dict[str, str]]:
        icd = self.build().icd()
        return interface_hash(icd), interface_map(icd)


def load(path: Path) -> PartRecord:
    return PartRecord(Path(path), json.loads(Path(path).read_text(encoding="utf-8")))


def discover(root: Path, folders: Iterable[str] = ("engines", "powerplants", "families", "components",
                                                   "accessories")) -> list[PartRecord]:
    found = []
    for folder in folders:
        base = Path(root) / folder
        if base.is_dir():
            found += [load(p) for p in sorted(base.rglob("*" + SUFFIX)) if ".venv" not in p.parts]
    return found


def validate(data: dict) -> list[str]:
    """Problems with one record's shape (no cross-record or build checks)."""
    problems = []
    for key in REQUIRED:
        if key not in data:
            problems.append(f"missing {key!r}")
    for key in sorted(set(data) - KEYS):
        problems.append(f"unknown key {key!r}")
    if data.get("schema", SCHEMA_ID) != SCHEMA_ID:
        problems.append(f"schema must be {SCHEMA_ID!r}")
    if "name" in data and not _NAME.match(str(data["name"])):
        problems.append("name: lower case letters, digits, '_', '.', '-'")
    if "version" in data and not _SEMVER.match(str(data["version"])):
        problems.append("version must be MAJOR.MINOR.PATCH")
    if "ata" in data and not _ATA.match(str(data["ata"])):
        problems.append("ata must look like 72, 72-00 or 74-20-00")
    eff = data.get("effectivity")
    if eff is not None and not (isinstance(eff, list) and eff and all(isinstance(e, str) and e for e in eff)):
        problems.append("effectivity must be a non-empty list of strings")
    if "source" in data:
        if not _SOURCE.match(str(data["source"])):
            problems.append("source must be 'package.module:function'")
        if not _HASH.match(str(data.get("interface_hash", ""))):
            problems.append("a record with a source needs interface_hash 'sha256:<16 hex>'")
        if not _valid_map(data.get("interfaces")):
            problems.append("a record with a source needs interfaces {'port:<name>': 'sha256:<16 hex>', ...}")
        history = data.get("history")
        if not (isinstance(history, list) and history):
            problems.append("a record with a source needs a history (one entry per version that changed the hash)")
        else:
            for i, entry in enumerate(history):
                if not isinstance(entry, dict) or set(entry) != {"version", "interface_hash", "interfaces"} \
                        or not _SEMVER.match(str(entry.get("version", ""))) \
                        or not _HASH.match(str(entry.get("interface_hash", ""))) or not _valid_map(entry.get("interfaces")):
                    problems.append(f"history[{i}] must be {{version, interface_hash, interfaces}}")
    elif {"interface_hash", "interfaces", "history"} & set(data):
        problems.append("interface_hash, interfaces and history need a source to compute them from")
    req = data.get("requires", {})
    if not isinstance(req, dict):
        problems.append("requires must map record names to version ranges such as '^1'")
        req = {}
    elif not all(isinstance(v, str) and valid_range(v) for v in req.values()):
        problems.append("requires must map record names to version ranges such as '^1'")
    consumes = data.get("consumes", {})
    if not isinstance(consumes, dict) or not all(
            k in req and isinstance(v, list) and all(isinstance(x, str) for x in v) for k, v in consumes.items()):
        problems.append("consumes must map a required record to the port or anchor names this part reads")
    return problems


def _valid_map(m: Any) -> bool:
    return isinstance(m, dict) and all(_ITEM.match(str(k)) and _HASH.match(str(v)) for k, v in m.items())


def _entry_ok(e: Any) -> bool:
    return isinstance(e, dict) and _SEMVER.match(str(e.get("version", ""))) is not None \
        and _valid_map(e.get("interfaces"))


def version_ok(data: dict) -> bool:
    return isinstance(data, dict) and _SEMVER.match(str(data.get("version", ""))) is not None


def history_problems(data: dict) -> list[str]:
    """The version rule, checked inside one record: a changed or removed interface needs a higher major, an added one
    at least a higher minor, and the record's current hashes are those of its last entry."""
    history = data.get("history") or []
    if not isinstance(history, list) or not all(_entry_ok(e) for e in history):
        return []  # validate() reports the shape
    problems = []
    for a, b in zip(history, history[1:]):
        prev, cur = parse_version(a["version"]), parse_version(b["version"])
        change, added, broken = classify(a["interfaces"], b["interfaces"])
        if cur <= prev:
            problems.append(f"history goes backwards: {a['version']} then {b['version']}")
        elif cur < parse_version(required_bump(change, a["version"])):
            what = f"changed or removed {', '.join(broken)}" if broken else f"added {', '.join(added)}"
            problems.append(f"{b['version']} {what} but needs at least {required_bump(change, a['version'])}")
        elif change != "breaking" and cur[0] > prev[0]:
            problems.append(f"{b['version']} bumps major but no interface changed or went; use a minor")
    if history:
        last = history[-1]
        if last["interfaces"] != data.get("interfaces") or last.get("interface_hash") != data.get("interface_hash"):
            problems.append("interfaces and interface_hash must equal the last history entry")
        if version_ok(data):
            now, then = parse_version(data["version"]), parse_version(last["version"])
            if now < then or now[0] != then[0]:
                problems.append(f"version {data['version']} must keep the major of the last history entry "
                                f"({last['version']}) and not be older")
    return problems


def compare_with_base(old: dict, new: dict) -> list[str]:
    """The version rule against the same record on the base branch."""
    if not old or not version_ok(old) or not version_ok(new) or "interface_hash" not in old:
        return []
    before, after = parse_version(old["version"]), parse_version(new["version"])
    if after < before:
        return [f"version went backwards since the base branch ({old['version']} -> {new['version']})"]
    if _valid_map(old.get("interfaces")) and _valid_map(new.get("interfaces")):
        change, added, broken = classify(old["interfaces"], new["interfaces"])
    else:
        change, added, broken = ("breaking" if old["interface_hash"] != new.get("interface_hash") else "none"), [], []
    need = required_bump(change, old["version"])
    if after < parse_version(need):
        what = f"changed or removed {', '.join(broken)}" if broken else \
            f"added {', '.join(added)}" if added else "changed its interfaces"
        return [f"since the base branch the part {what}: {old['version']} -> {new['version']}, needs at least {need}"]
    return []


def consumers_of(records: Iterable[PartRecord], name: str) -> list[PartRecord]:
    return [r for r in records if name in r.requires]


__all__ = [
    "SCHEMA_ID", "SUFFIX", "PartRecord", "classify", "compare_with_base", "consumers_of", "discover",
    "history_problems", "interface_hash", "interface_map", "load", "parse_version", "required_bump", "satisfies",
    "valid_range", "validate", "version_ok",
]
