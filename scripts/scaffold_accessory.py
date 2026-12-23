#!/usr/bin/env python3
"""Scaffold a new standalone Explore accessory package in `medis`.

Standard library only (no CAD runtime required). Creates:
  - accessories/<slug>/__init__.py
  - accessories/<slug>/spec.py
  - accessories/<slug>/geometry.py
  - accessories/<slug>/models.py
  - accessories/<slug>/README.md
  - scripts/explore_accessories/<slug>.py
  - scripts/test_<slug>.py

Usage:
    python3 scripts/scaffold_accessory.py bendix_psh_5bd \
      --model-id bendix-stromberg-psh-5bd \
      --title "Bendix-Stromberg PSH-5BD pressure carburetor" \
      --designation "Bendix-Stromberg PSH-5BD · horizontal pressure carburetor" \
      --issue 353
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _validate_slug(slug: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_]*", slug):
        raise SystemExit(f"Invalid Python package slug: {slug!r} (use lowercase letters, digits, underscores)")
    return slug


def _validate_model_id(model_id: str) -> str:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", model_id):
        raise SystemExit(f"Invalid Explore model_id: {model_id!r} (use lowercase kebab-case)")
    return model_id


def _write(path: Path, content: str, force: bool) -> None:
    if path.exists() and not force:
        raise SystemExit(f"Refusing to overwrite existing file: {path.relative_to(ROOT)} (pass --force to overwrite)")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}")


def scaffold(slug: str, model_id: str, title: str, designation: str, issue: int, force: bool = False) -> None:
    pkg = ROOT / "accessories" / slug
    upper = slug.upper()

    _write(
        pkg / "__init__.py",
        f'"""{title} standalone teaching accessory package."""\n',
        force,
    )

    _write(
        pkg / "spec.py",
        f'''"""Evidence-tagged engineering specification for {title} (millimetres)."""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DER = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
UNR = EvidenceStatus.UNRESOLVED

SPEC: dict[str, Claim] = {{
    "flange_thickness": mm_claim("flange_thickness", 10.0, REC, "Provisional — replace from dossier"),
    "bore_diameter": in_claim("bore_diameter", 2.0, REC, "Provisional — replace from dossier"),
}}


def mm(name: str) -> float:
    return SPEC[name].mm
''',
        force,
    )

    _write(
        pkg / "geometry.py",
        f'''"""Parametric build123d geometry for {title}.

Local frame (accessories/README.md contract):
  - Mounting face at X = 0
  - Mounting/barrel/drive axis along +X away from the engine
  - Bolt-pattern centre at (0, 0, 0), +Z up in installed orientation
"""

from __future__ import annotations

import build123d as bd

from .spec import SPEC, mm
from core.ports import BoltPattern, Frame, Port

BODY_COLOR = "#2c3137"


def mount_port() -> Port:
    return Port(
        "mount",
        Frame((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        kind="pad",
        size=mm("bore_diameter"),
        bolts=BoltPattern.rectangular(60.0, 60.0, 8.6),
        source=SPEC["bore_diameter"].source,
    )


def build_{slug}_parts(cutaway: bool = True) -> list[tuple[str, bd.Shape, str]]:
    """Return [(unique_part_name, solid, hex_srgb_color), ...]."""
    raise NotImplementedError("Implement parametric geometry from spec.py and research dossier")
''',
        force,
    )

    _write(
        pkg / "models.py",
        f'''"""Standalone text-to-cad entrypoints for {title}."""

from __future__ import annotations

import build123d as bd
from cad import model

from accessories.{slug}.geometry import build_{slug}_parts


def _assembly(label: str, parts: list[tuple[str, bd.Shape, str]]) -> bd.Compound:
    children = []
    for name, shape, color in parts:
        shape.label = name
        shape.color = bd.Color(color)
        children.append(shape)
    return bd.Compound(label=label, children=children)


@model
def {slug}_cutaway() -> bd.Compound:
    return _assembly("{title} (sectioned cutaway)", build_{slug}_parts(cutaway=True))


@model
def {slug}_exterior() -> bd.Compound:
    return _assembly("{title} (closed exterior)", build_{slug}_parts(cutaway=False))


if __name__ == "__main__":
    {slug}_cutaway()
    {slug}_exterior()
''',
        force,
    )

    _write(
        pkg / "README.md",
        f'''# {title}

Reconstructed teaching study for [#{issue}](https://github.com/Gideonamani/medis/issues/{issue}).
Not for airworthiness, overhaul, or maintenance certification.

## Local coordinate frame

- Origin `(0, 0, 0)` at the centre of the engine-mounting flange face (`X = 0`).
- `+X` runs away from the mounting pad along the main axis.
- `+Z` is up in the documented installed orientation.

## Evidence & unresolved items

Populate from `spec.py` (`core.evidence.summarize_claims(SPEC)`), verified primary sources,
and physical measurement checklist items.

## Verification

```bash
.venv/bin/python -m unittest -v scripts.test_{slug}
.venv/bin/python scripts/bake_preview_model.py --model {model_id} --out build/preview-bake --allow-dirty
```
''',
        force,
    )

    _write(
        ROOT / "scripts" / "explore_accessories" / f"{slug}.py",
        f'''"""{title}, issue #{issue}.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

from accessory_motion import Accessory, Move, Slide, Spin, Swing

{upper} = Accessory(
    model_id="{model_id}",
    title="{title}",
    issue={issue},
    build="accessories.{slug}.geometry:build_{slug}_parts",
    kwargs={{"cutaway": True}},
    sources=("accessories/{slug}/geometry.py", "accessories/{slug}/spec.py"),
    groups=(
        (r".", "housing", "Housing and internals"),
    ),
    spins=(),
    swings=(),
    slides=(),
    cycle_s=6.0,
    operating_note="Illustrative operating cycle — replace with documented mechanism summary.",
    explode=(),
    explode_s=6.0,
    explode_note="Staged teardown along clear paths; reverse plays reassembly.",
    scope="{title}. Reconstructed teaching geometry from research dossier.",
    tolerance=0.08,
    registry={{
        "name": "{title}",
        "designation": "{designation}",
        "evidenceTier": "reconstructed",
        "summary": "Standalone {title} with sectioned internals, shown operating and taken apart.",
        "engineeringScope": "Reconstructed teaching study from primary OEM manual and hardware photos.",
        "sourcePath": "accessories/{slug}/",
        "productionTarget": "4212PistonEngine / {model_id}",
        "defaultView": {{"azimuthDeg": 35, "elevationDeg": 20, "distanceScale": 2.3}},
    }},
)

ACCESSORIES = ({upper},)
''',
        force,
    )

    _write(
        ROOT / "scripts" / f"test_{slug}.py",
        f'''"""Geometry, datum, clearance and motion tests for {title}."""

from __future__ import annotations

import importlib.util
import unittest


class {slug.title().replace("_", "")}SpecTest(unittest.TestCase):
    def test_spec_claims_present(self):
        from accessories.{slug}.spec import SPEC

        self.assertGreater(len(SPEC), 0)
        for key, claim in SPEC.items():
            self.assertEqual(claim.name, key)
            self.assertTrue(claim.source)


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class {slug.title().replace("_", "")}BuildTest(unittest.TestCase):
    def test_solids_valid_and_clear_explode(self):
        from accessories.{slug}.geometry import build_{slug}_parts
        from scripts.bake_accessory import ACCESSORIES, explode_path_report

        parts = build_{slug}_parts(cutaway=True)
        names = [n for n, _, _ in parts]
        self.assertEqual(len(names), len(set(names)))
        for name, solid, color in parts:
            with self.subTest(part=name):
                self.assertTrue(solid.is_valid)
                self.assertGreater(solid.volume, 0)
                self.assertTrue(color)
        report = explode_path_report(ACCESSORIES["{model_id}"], parts)
        self.assertEqual(report["static_overlaps"], {{}})
        self.assertTrue(report["clear"], report["clashes"][:5])


if __name__ == "__main__":
    unittest.main()
''',
        force,
    )

    print(
        "\nNext steps:\n"
        f"  1. Add {model_id!r} to .github/workflows/bake-preview-models.yml (options: and all) models=...;;)\n"
        f"  2. Populate accessories/{slug}/spec.py, geometry.py, README.md, and scripts/explore_accessories/{slug}.py\n"
        f"  3. Bake & verify: .venv/bin/python scripts/bake_preview_model.py --model {model_id} --out build/preview-bake --allow-dirty"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", type=_validate_slug, help="Python package slug under accessories/ (e.g. bendix_psh_5bd)")
    parser.add_argument("--model-id", required=True, type=_validate_model_id, help="Explore library kebab-case ID")
    parser.add_argument("--title", required=True, help="Human-readable accessory title")
    parser.add_argument("--designation", required=True, help="Card subtitle / OEM designation")
    parser.add_argument("--issue", required=True, type=int, help="Tracking GitHub issue number")
    parser.add_argument("--force", action="store_true", help="Overwrite existing scaffold files")
    args = parser.parse_args()
    scaffold(args.slug, args.model_id, args.title, args.designation, args.issue, args.force)


if __name__ == "__main__":
    main()
