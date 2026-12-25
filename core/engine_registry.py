"""Every engine of this repository, from the `engine.json` in its folder under `engines/`: its one registry entry.

The bake, the checks, the motion, the part sorting and the status page read it, so adding an engine edits no list.
A new folder with a `spec.py` and no `engine.json` fails `scripts/test_engine_registry.py`.

What an entry says (schema `medis.engine/v1`):

- `order`: its place in every list. `model`, `type_certificate`, `parts_catalogue`, `notes`: what it is.
- `family`: the package under `families/` whose builders make it.
- `model_id`, `short`: its Preview Lab model and the short name in check and file names. `library`: the shared part
  library it is baked into, and `library_base` on the one engine whose part names that library keeps.
- `store`: prefix of its groups' names in the geometry store, for an engine whose installation reads them from there.
- `assembly_of`: the engine whose `assemblies/standalone_engine.py` builds it, when it has none of its own.
- `part_names`: how its parts are named (`scripts/part_sorting.NAMING`). `running_gear`: what turns in it
  (`scripts/engine_motion.GEAR`). Both are stated, never assumed from the family.
- `audit`: the script and CI shard of its full-assembly check.
- `part_numbers`: {number the family draws a part under: this engine's own}, for a part that is the same drawing with
  another number. Its parts carry its own; code that knows parts by name reads `as_drawn(name)`.
- `size_gaps`: published sizes the model is known to miss, in mm (`scripts/published_sizes.py`).
- `draft`: what an engine still being modelled lacks. It is held in `DRAFTS`, not `ENGINES`, so nothing bakes, checks or
  publishes it yet, and it may leave out `audit` and `contract`. Finishing the engine means deleting this field.
- `contract`: the words of its web contract. `card`: its first Preview Lab library card.

Standard library only: the fast checks import it.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "medis.engine/v1"
REQUIRED = ("order", "model", "family", "type_certificate", "parts_catalogue", "model_id", "short", "part_names",
            "running_gear", "audit", "size_gaps", "contract")


@dataclass(frozen=True)
class Engine:
    """One engine and its registry entry."""

    engine_id: str  # its folder under engines/
    record: Mapping = field(repr=False, hash=False, compare=False)

    @property
    def model(self) -> str:
        """The type designation, as the type certificate writes it."""
        return self.record["model"]

    @property
    def type_certificate(self) -> str:
        return self.record["type_certificate"]

    @property
    def parts_catalogue(self) -> str:
        """Its own illustrated parts catalogue (references/register.json)."""
        return self.record["parts_catalogue"]

    @property
    def model_id(self) -> str:
        return self.record["model_id"]

    @property
    def short(self) -> str:
        return self.record["short"]

    @property
    def package(self) -> str:
        return f"engines.{self.engine_id}"

    @property
    def folder(self) -> Path:
        return ROOT / "engines" / self.engine_id

    @property
    def assembly_module(self) -> str:
        """The module whose `standalone_groups` builds the engine."""
        return f"engines.{self.record.get('assembly_of', self.engine_id)}.assemblies.standalone_engine"

def _read(path: Path) -> Engine:
    record = json.loads(path.read_text(encoding="utf-8"))
    needed = [k for k in REQUIRED if k not in ("audit", "contract")] if record.get("draft") else REQUIRED
    missing = [key for key in needed if key not in record]
    if record.get("schema") != SCHEMA or missing:
        raise ValueError(f"{path.relative_to(ROOT)} is not a complete {SCHEMA} entry; missing: {missing}")
    return Engine(path.parent.name, record)


_ALL = sorted(map(_read, (ROOT / "engines").glob("*/engine.json")), key=lambda e: (e.record["order"], e.engine_id))
ENGINES: dict[str, Engine] = {e.engine_id: e for e in _ALL if not e.record.get("draft")}
DRAFTS: dict[str, Engine] = {e.engine_id: e for e in _ALL if e.record.get("draft")}


def engine(engine_id: str) -> Engine:
    try:
        return ENGINES[engine_id]
    except KeyError:
        raise KeyError(f"Unknown engine {engine_id!r}; engines/*/engine.json has {sorted(ENGINES)}") from None


def by_model_id(model_id: str) -> Engine | None:
    """The engine a Preview Lab model shows on its own, or None (an installation or an accessory)."""
    return next((e for e in ENGINES.values() if e.model_id == model_id), None)


def libraries() -> dict[str, tuple[str, ...]]:
    """Each shared part library and its member models, its `library_base` first (that engine keeps its own part names,
    so it must not change once published), then the rest in registry order."""
    members: dict[str, list[Engine]] = {}
    for e in ENGINES.values():
        if e.record.get("library"):
            members.setdefault(e.record["library"], []).append(e)
    return {lib: tuple(e.model_id for e in sorted(es, key=lambda e: not e.record.get("library_base")))
            for lib, es in members.items()}


_DRAWN = {own: drawn for e in _ALL for drawn, own in e.record.get("part_numbers", {}).items()}


def as_drawn(name: str) -> str:
    """A part's name with the number its family draws it under, whichever engine's own number it carries: what rules that
    know parts by name are written for, so an engine with other numbers adds to none of them."""
    for own, drawn in _DRAWN.items():
        name = name.replace(own, drawn)
    return name
