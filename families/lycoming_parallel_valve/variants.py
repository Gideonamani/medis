"""The engines of the Lycoming parallel-valve family, and what each one is made of (issue #330, slice 1).

An `EngineVariant` names an engine's evidence-tagged spec, its mating interfaces and its accessory configurations, so a
builder or a check can be handed "the O-320-D2J" instead of importing one engine's modules by name. The cranktrain builders take a variant (slice 2), and the O-320-D2J's assembly builds any registered
wide-deck carburetted O-320 (slice 3); the O-320-E2D is the first engine added that way.

Adding an engine to the family starts here: a folder under `engines/` with `spec.py` (starting from `BASELINE`),
`interfaces.py` and `configurations/*.json`, and one entry in `VARIANTS`. `scripts/test_engine_variants.py` fails when
an engine folder is missing from the registry or the registry names something that is not there.

A `preview.json` beside them (`medis.engine-preview/v1`) puts the engine in the Preview Lab with no code of its own: the
bake, its CI assembly audit, its contract's words, its first library card and its family part library are all read
from it (`preview_engines`, `family_libraries`). An engine with no `assemblies/standalone_engine.py` is built from the
O-320-D2J's groups with its own spec and interfaces.

Standard library only: the fast checks import it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cached_property
from importlib import import_module
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class EngineVariant:
    """One engine of the family: where its spec, interfaces and configurations live."""

    engine_id: str  # its folder under engines/
    model: str  # the type designation, as the type certificate writes it
    type_certificate: str  # FAA type certificate data sheet
    parts_catalogue: str  # its own illustrated parts catalogue (references/register.json)
    notes: str = ""

    @property
    def package(self) -> str:
        return f"engines.{self.engine_id}"

    @property
    def folder(self) -> Path:
        return ROOT / "engines" / self.engine_id

    @cached_property
    def spec_module(self) -> ModuleType:
        return import_module(f"{self.package}.spec")

    @cached_property
    def interfaces(self) -> ModuleType:
        return import_module(f"{self.package}.interfaces")

    @property
    def spec(self):
        """Attribute access to the values (`variant.spec.bore`), as the builders read the engine's `S` today."""
        return self.spec_module.S

    @property
    def claims(self) -> dict:
        """Every evidence-tagged claim of the engine, family baseline included."""
        return dict(self.spec_module.SPEC)

    @cached_property
    def hardware(self):
        """The small hardware read from the engine's own parts catalogue (`parts_list.HardwareList`), or None until its
        catalogue has been checked. An engine never takes another's."""
        if not (self.folder / "hardware_list.py").is_file():
            return None
        return import_module(f"{self.package}.hardware_list").HARDWARE

    def own_claims(self) -> dict:
        """The claims the engine adds to the family baseline or overrides there: what makes it this engine."""
        from families.lycoming_parallel_valve.baseline_spec import BASELINE

        return {name: claim for name, claim in self.claims.items()
                if name not in BASELINE or claim is not BASELINE[name]}

    @cached_property
    def preview(self) -> dict | None:
        """The engine's Preview Lab record (`preview.json`), or None when it has none."""
        path = self.folder / "preview.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    @property
    def assembly_module(self) -> str:
        """The module whose `standalone_groups` builds the engine: its own, or the O-320-D2J's (which takes
        `engine_id`)."""
        own = self.folder / "assemblies" / "standalone_engine.py"
        return f"{self.package}.assemblies.standalone_engine" if own.is_file() else \
            "engines.lycoming_o320_d2j.assemblies.standalone_engine"

    def standalone_groups(self, **kwargs) -> list[tuple[str, object, tuple]]:
        """(name, group function, its arguments) in assembly order, from `assembly_module` (the D2J's is told
        which engine to build)."""
        module = import_module(self.assembly_module)
        if self.assembly_module.startswith(f"{self.package}."):
            return module.standalone_groups(**kwargs)
        return module.standalone_groups(engine_id=self.engine_id, **kwargs)

    def configuration_ids(self) -> list[str]:
        return sorted(p.stem for p in (self.folder / "configurations").glob("*.json"))

    def configuration(self, configuration_id: str) -> dict:
        path = self.folder / "configurations" / f"{configuration_id}.json"
        if not path.is_file():
            raise KeyError(f"{self.engine_id} has no configuration {configuration_id!r}; "
                           f"it has {self.configuration_ids()}")
        return json.loads(path.read_text(encoding="utf-8"))


VARIANTS: dict[str, EngineVariant] = {
    variant.engine_id: variant
    for variant in (
        EngineVariant("lycoming_io320_b1a", "IO-320-B1A", "1E12", "PC-O-320-B1A",
                      "Fuel injected (RSA-5AD1), Type 2 (18 deg) dynafocal mounts; the PA-30 installation's engine."),
        EngineVariant("lycoming_o320_d2j", "O-320-D2J", "E-274", "PC-O-320-D2J",
                      "Carburetted (MA-4SPA), Type 1 (30 deg) dynafocal mounts; the Cessna 172P installation's engine."),
        EngineVariant("lycoming_o320_e2d", "O-320-E2D", "E-274", "PC-203-6",
                      "150 hp, 7.00:1 pistons; otherwise the D2J's parts. First pilot of the family template (#330)."),
        EngineVariant("lycoming_o320_d2g", "O-320-D2G", "E-274", "PC-203-9",
                      "160 hp; the D2J's parts with an LW-15472 fuel pump and impulse/plain Slick magnetos. Data only."),
        EngineVariant("lycoming_o320_e2h", "O-320-E2H", "E-274", "PC-203-8",
                      "150 hp; the E2D's parts with Bendix S-20 magnetos and the fuel pump pad covered. Data only."),
    )
}


def variant(engine_id: str) -> EngineVariant:
    """The registered engine `engine_id` (its folder name under engines/)."""
    try:
        return VARIANTS[engine_id]
    except KeyError:
        raise KeyError(f"Unknown engine {engine_id!r}; the family has {sorted(VARIANTS)}") from None


def preview_engines() -> list[EngineVariant]:
    """The engines with a Preview Lab record, in registry order."""
    return [v for v in VARIANTS.values() if v.preview is not None]


def family_libraries() -> dict[str, tuple[str, ...]]:
    """Each shared part library and its member models, its `library_base` first (that engine keeps its own part
    names, so it must not change once published), then the rest in registry order."""
    members: dict[str, list[EngineVariant]] = {}
    for v in preview_engines():
        if v.preview.get("library"):
            members.setdefault(v.preview["library"], []).append(v)
    return {lib: tuple(v.preview["model_id"] for v in sorted(vs, key=lambda v: not v.preview.get("library_base")))
            for lib, vs in members.items()}
