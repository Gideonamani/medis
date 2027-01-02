#!/usr/bin/env python3
"""Run the repository's automated checks, the same way on a laptop and in CI.

    python scripts/ci_checks.py --fast          # no CAD runtime needed: registry, spec invariants, unit tests, docs, status
    python scripts/ci_checks.py                 # everything, including the CAD builds (needs requirements.lock installed)
    python scripts/ci_checks.py --only firewall-forward --only build-oil-sump
    python scripts/ci_checks.py --list
    python scripts/ci_checks.py --shard pa30-propeller     # one CI shard (see SHARDS)
    python scripts/ci_checks.py --merge build/ci-shards/*/ci-results.json --out build/ci

Every check declares what is expected of it:

* ``pass``       must succeed, or the run fails.
* ``known_fail`` is a build that is known to fail under the pinned toolchain, with the reason written down. It does not
                 fail the run, but if it starts to *pass* the run fails (``XPASS``) so the entry gets promoted to
                 ``pass`` and the regression guard is not lost.

Results are written to ``<out>/ci-results.json`` together with the exact toolchain, so a release descriptor can cite them.

CI runs the CAD checks as parallel shards: each slow check gets a shard of its own and every other check goes in the
``general`` shard. The ``scope`` job reads ``--list-shards`` to build its matrix, so a new check is never left out, and
``--merge`` puts the shard results back into one ``ci-results.json``. The merge fails when a check is missing or ran twice.

On a pull request CI runs only the CAD checks a change can reach (``--changed``). Each check's reach is the static
import closure of its entry script and module arguments (``ast``, stdlib only), with the modules the engine registry
imports by a computed name (``families/lycoming_parallel_valve/variants.py``): a changed ``.py`` file selects the
checks whose closure holds it, and a changed data file selects the checks with a module in its project folder
(``engines/<engine>``, ``powerplants/<installation>``) or top-level package. Anything the
graph cannot vouch for runs every check: the toolchain lock, workflows, ``tools/``, this file, a deleted or renamed
module, and a data file in a folder with no Python. A skipped check is recorded as ``unaffected``, so the merge still
sees every check once. A push to ``main`` is scoped the same way against the commit ``main`` was at before the push,
but only when CI's ``verify`` passed on that commit (issue #328); otherwise it runs everything. Manual runs and the
weekly schedule always run everything.

A pull request and a push to `main` also skip a check that already passed on the same inputs (``--passed``): `inputs_key`
hashes every file the rules above say the check can read, and `verify` keeps the keys of the checks that passed. So a
second push runs only what it changed, and what failed. The weekly run and manual runs skip nothing.

    python scripts/ci_checks.py --changed changed.txt --plan          # {"cad": ..., "shards": [...], "unaffected": [...]}
    python scripts/ci_checks.py --changed changed.txt --shard general # run the affected checks of one shard
"""

from __future__ import annotations

import argparse
import ast
import functools
import hashlib
import importlib.metadata as metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
SCRIPTS = ROOT / "scripts"
# Plain scripts named test_*.py that are run directly rather than by unittest.
SCRIPT_STYLE_TESTS = {"test_io320_spec"}
WEB_EXPORT_MODULES = ROOT / "tools" / "web-export" / "node_modules"
SCHEMA = "lycoming.ci-results/v1"


if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.engine_registry import ENGINES, engine  # noqa: E402  (standard library only)


def _full_assembly(engine_id: str) -> Check:
    """The full-assembly check of an engine, from the `audit` of its registry entry. The engines of one shard share a job and a
    store, so a pair of parts that several of them have is measured once (#481)."""
    from families.lycoming_parallel_valve.variants import VARIANTS

    e = engine(engine_id)
    script = e.record["audit"]["script"]
    named = ("--engine", engine_id) if e.record["part_names"] == "o320" else ()
    return Check(f"{e.short}-full-assembly", (PY, script, *named, "--json-out", f"{{out}}/{e.short}_full_assembly.json"), "cad",
                 timeout=2400, shard=e.record["audit"]["shard"], engines=(engine_id,) if engine_id in VARIANTS else None)


@dataclass(frozen=True)
class Check:
    name: str
    argv: tuple[str, ...]
    kind: str  # "fast" (stdlib only), "cad" (needs cad + build123d), "node" (cad plus tools/web-export installed)
    expect: str = "pass"
    reason: str = ""
    timeout: int = 900
    shard: str = "general"  # the CI job that runs it; give a check its own shard once it takes minutes
    # The family engines whose own modules it loads by name (families/.../variants.py). None works them out: the engines
    # its command line names, or else all of them. A check that loads an engine missing from here fails (`run_check`).
    engines: tuple[str, ...] | None = None


def unit_test_modules() -> list[str]:
    return [f"scripts.{p.stem}" for p in sorted(SCRIPTS.glob("test_*.py")) if p.stem not in SCRIPT_STYLE_TESTS]


# A test that can skip says so in its source. Those modules run again in a CAD shard, where a skip is a failure.
CAN_SKIP = re.compile(r"\bskip(Unless|If|Test)\b|\bSkipTest\b")
MOTION_TESTS = ("scripts.test_engine_motion", "scripts.test_valvetrain_motion", "scripts.test_bake_web_motion",
                "scripts.test_io320_motion_bake", "scripts.test_pa30_installation_bake")
CACHE_TESTS = ("scripts.test_geometry_cache", "scripts.test_shared_parts")


def cad_unit_test_modules() -> list[str]:
    """Every unit test module that may skip without the CAD toolchain. Found, not listed, so that none is forgotten."""
    return [m for m in unit_test_modules() if CAN_SKIP.search((SCRIPTS / f"{m.split('.')[1]}.py").read_text(encoding="utf-8"))]


AIRCRAFT_TESTS = ("scripts.test_pa24_", "scripts.test_pa30_")  # they build a whole powerplant and take minutes: a shard each
# The Comanche's took 27 of their 30 minutes together. These two modules take most of that, so each has a check of its own.
PA24_LONG_TESTS = ("scripts.test_pa24_installation", "scripts.test_pa24_placement")


def _other_cad_tests(aircraft: str | None = None, leave_out: tuple[str, ...] = ()) -> list[str]:
    """The modules of one aircraft's own check, or the ones without a check of their own."""
    return [m for m in cad_unit_test_modules() if m not in (*MOTION_TESTS, *CACHE_TESTS, *leave_out)
            and (m.startswith(aircraft) if aircraft else not m.startswith(AIRCRAFT_TESTS))]


FILLET = "Fillet algorithm failed under cad 0.11.20 / build123d 0.13.0 / OCP 8.0.1.1; it failed the same way on main before CI existed."

CHECKS: tuple[Check, ...] = (
    Check("components-validate", (PY, "-m", "components", "validate"), "fast"),
    Check("checkpoints", (PY, "scripts/check_checkpoints.py"), "fast"),
    Check("spec-invariants", (PY, "scripts/test_io320_spec.py"), "fast"),
    Check("unit-tests", (PY, "scripts/run_unit_tests.py", *unit_test_modules(), "--elsewhere", *cad_unit_test_modules()), "fast",
          timeout=1800),  # the `general` shard has the CAD toolchain: there it leaves the CAD modules to the seven checks below
    Check("part-versions", (PY, "scripts/check_part_versions.py"), "fast"),
    Check("layers", (PY, "scripts/check_layers.py"), "fast"),
    Check("compile", (PY, "-m", "compileall", "-q", "core", "families", "components", "engines", "powerplants", "accessories", "scripts"), "fast"),
    Check("status-fresh", (PY, "scripts/generate_status.py", "--check"), "fast"),
    Check("build-oil-sump", (PY, "scripts/smoke_build.py", "engines.lycoming_io320_b1a.subassemblies.oil_sump_accessory", "build_oil_sump"), "cad"),
    # A study no assembly uses: nothing else would build it.
    Check("build-oil-pump-study", (PY, "scripts/smoke_build.py", "engines.lycoming_io320_b1a.subassemblies.accessory_housing_oil_pump", "build_accessory"), "cad"),
    # Skipped by `unit-tests`, which has no build123d. Together these seven hold every module that can skip.
    Check("geometry-cache", (PY, "scripts/run_unit_tests.py", *CACHE_TESTS), "cad"),
    Check("cad-unit-tests", (PY, "scripts/run_unit_tests.py", *_other_cad_tests()), "cad",
          timeout=1800, shard="unit-tests"),
    Check("cad-unit-tests-pa24", (PY, "scripts/run_unit_tests.py", *_other_cad_tests("scripts.test_pa24_", PA24_LONG_TESTS)), "cad",
          timeout=1800, shard="unit-tests-pa24"),
    Check("cad-unit-tests-pa24-installation", (PY, "scripts/run_unit_tests.py", PA24_LONG_TESTS[0]), "cad",
          timeout=1800, shard="unit-tests-pa24-installation"),
    Check("cad-unit-tests-pa24-placement", (PY, "scripts/run_unit_tests.py", PA24_LONG_TESTS[1]), "cad",
          timeout=1800, shard="unit-tests-pa24-placement"),
    Check("cad-unit-tests-pa30", (PY, "scripts/run_unit_tests.py", *_other_cad_tests("scripts.test_pa30_")), "cad",
          timeout=1800, shard="unit-tests-pa30"),
    # The shared operating mechanism, the valve train and the bakes that use them.
    Check("motion-tests", (PY, "scripts/run_unit_tests.py", *MOTION_TESTS), "cad"),
    Check("pa30-routes", (PY, "scripts/check_pa30_routes.py", "--fast", "{out}/pa30_routes.json"), "cad"),
    Check("pa30-nacelle", (PY, "scripts/check_pa30_nacelle.py", "{out}/pa30_nacelle.json"), "cad"),
    Check("firewall-forward", (PY, "scripts/check_firewall_forward.py", "{out}/firewall_forward"), "cad"),
    Check("io320-plumbing", (PY, "scripts/check_io320_plumbing.py", "{out}/io320_plumbing.json"), "cad", shard="io320-plumbing",
          engines=("lycoming_io320_b1a",)),
    Check("c172p-propeller", (PY, "scripts/check_c172p_propeller.py", "{out}/c172p_propeller", "--no-export"), "cad", shard="c172p-propeller",
          engines=("lycoming_o320_d2j",)),
    Check("pa30-propeller", (PY, "scripts/check_pa30_propeller.py", "{out}/pa30_propeller", "--no-export"), "cad", shard="pa30-propeller",
          engines=("lycoming_io320_b1a",)),
    Check("d2j-castings", (PY, "scripts/check_d2j_casting_rebuild.py", "--out", "{out}/d2j_castings"), "cad", shard="d2j-castings"),
    Check("d2j-accessories", (PY, "scripts/check_d2j_accessories.py", "--out", "{out}/d2j_accessories"), "cad", shard="d2j-castings"),
    Check("d2j-accessories-installed", (PY, "scripts/check_d2j_accessories.py", "--out", "{out}/d2j_accessories_installed", "--installed"),
          "cad", timeout=1800, shard="d2j-accessories"),
    Check("c172p-filler-mount", (PY, "scripts/check_c172p_filler_mount.py", "--json", "{out}/c172p-filler.json"), "cad",
          shard="d2j-accessories"),
    Check("d2j-ignition", (PY, "scripts/check_d2j_ignition.py"), "cad", shard="d2j-sump-interface"),
    Check("psh5bd-carburetor", (PY, "scripts/check_bendix_psh5bd.py", "{out}/psh5bd.json"), "cad", timeout=1800,
          shard="psh5bd"),
    Check("lw15472-fuel-pump", (PY, "scripts/check_lycoming_lw15472.py", "{out}/lw15472.json"), "cad", timeout=1800,
          shard="lw15472"),
    Check("slick-4250-4251", (PY, "scripts/check_slick_4250.py", "{out}/slick_4250.json"), "cad", timeout=1800,
          shard="slick-4250"),
    Check("slick-6351", (PY, "scripts/check_slick_6351.py", "{out}/slick_6351.json"), "cad", timeout=1800, shard="slick-6351"),
    Check("rem38e", (PY, "scripts/check_champion_rem38e.py", "{out}/rem38e.json"), "cad", shard="slick-6351"),
    Check("ma45", (PY, "scripts/check_marvel_schebler_ma45.py", "{out}/ma45.json"), "cad", shard="slick-6351"),
    Check("erb8011-starter", (PY, "scripts/check_kelly_erz_8011.py", "{out}/erb8011.json"), "cad", timeout=1800, shard="slick-6351"),
    Check("pcu5000-governor", (PY, "scripts/check_jihostroj_pcu5000.py", "{out}/pcu5000.json"), "cad", shard="slick-6351"),
    Check("alx8521-alternator", (PY, "scripts/check_prestolite_alx8521.py", "{out}/alx8521.json"), "cad", timeout=1800, shard="slick-6351"),
    # The cam-driven valve train of both O-320-D2J web models (issue #153): lobes against tappets, the pushrod, rocker
    # and valve chain against each other, and the valves against the piston, across sampled crank angles.
    Check("valvetrain-motion", (PY, "scripts/check_valvetrain_motion.py", "--json", "{out}/valvetrain_motion.json"),
          "cad", timeout=1800, shard="valvetrain-motion"),
    # The rear timing gear train both O-320-D2J web models turn (issue #205): the gear-train graph, and the CAD tooth
    # outlines turned the way the bakes turn them, at every operating keyframe and at angles that divide no pitch.
    Check("gear-train-motion", (PY, "scripts/check_gear_train_motion.py", "--json", "{out}/gear_train_motion.json"),
          "cad", shard="valvetrain-motion"),
    # The O-320-H2AD is of another family: its part checks load none of the registered engines, so `engines=()`.
    # The O-320-H2AD's crankshaft, rods, pistons, camshaft and gears (issue #450): an engine of another family.
    Check("h2ad-cranktrain", (PY, "scripts/check_h2ad_cranktrain.py", "--json", "{out}/h2ad_cranktrain.json"), "cad",
          timeout=1800, shard="h2ad", engines=()),
    # Its crankcase (LW-18652): the halves, bearings, studs and bolts against each other and the turning crank train.
    Check("h2ad-crankcase", (PY, "scripts/check_h2ad_crankcase.py", "--json", "{out}/h2ad_crankcase.json"), "cad",
          timeout=2400, shard="h2ad-crankcase", engines=()),
    # Its cylinders (LW-15318): valves, stud-mounted rockers and pushrods through their lift, in the case and running.
    Check("h2ad-cylinders", (PY, "scripts/check_h2ad_cylinders.py", "--part", "solids", "--part", "mechanism", "--part", "installed",
                             "--json", "{out}/h2ad_cylinders.json"), "cad", timeout=1800, shard="h2ad-cylinders", engines=()),
    Check("h2ad-cylinders-running", (PY, "scripts/check_h2ad_cylinders.py", "--part", "running", "--json",
                                     "{out}/h2ad_cylinders_running.json"), "cad", timeout=1800, shard="h2ad-cylinders-running", engines=()),
    # Its sump, carburettor, intake pipes, oil pump and filter: fits, the pump's mesh, and the turning parts inside.
    Check("h2ad-oil-and-induction", (PY, "scripts/check_h2ad_oil_and_induction.py", "--json", "{out}/h2ad_oil_and_induction.json"), "cad",
          timeout=1800, shard="h2ad-oil-and-induction", engines=()),
    # Its magneto, starter, alternator, ignition leads, drain tubes and baffles: fits, both meshes, and the turning parts.
    Check("h2ad-electrical", (PY, "scripts/check_h2ad_electrical.py", "--json", "{out}/h2ad_electrical.json"), "cad",
          timeout=1800, shard="h2ad-electrical", engines=()),
    # The whole engine: every part present, grounded, sorted and movable, as its web bake needs.
    _full_assembly("lycoming_o320_h2ad"),
    # The O-540-A4E5: its case halves against the crankshaft, rods, pistons and camshaft over a full cycle.
    Check("o540-case", (PY, "scripts/check_o540_a4e5_case.py", "--json", "{out}/o540_case.json"), "cad", shard="o540", engines=()),
    Check("o540-sump", (PY, "scripts/check_o540_a4e5_sump.py", "--json", "{out}/o540_sump.json"), "cad", shard="o540", engines=()),
    Check("o540-housing", (PY, "scripts/check_o540_a4e5_housing.py", "--json", "{out}/o540_housing.json"), "cad", shard="o540", engines=()),
    Check("o540-gears", (PY, "scripts/check_o540_a4e5_gears.py", "--json", "{out}/o540_gears.json"), "cad", shard="o540", engines=()),
    Check("o540-front", (PY, "scripts/check_o540_a4e5_front.py", "--json", "{out}/o540_front.json"), "cad", shard="o540", engines=()),
    Check("o540-ignition", (PY, "scripts/check_o540_a4e5_ignition.py", "--json", "{out}/o540_ignition.json"), "cad", shard="o540", engines=()),
    # Both O-540s: nothing that moves passes through anything else, all the way round. Each takes the parts its full assembly check stored.
    *(Check(f"{short}-moving", (PY, "scripts/check_moving_clearance.py", "--engine", engine_id, "--json", f"{{out}}/{short.replace('-', '_')}_moving.json"),
            "cad", timeout=2400, shard=f"{short}-full-assembly")
      for short, engine_id in (("o540", "lycoming_o540_a4e5"), ("o540-a1d5", "lycoming_o540_a1d5"))),
    # The four lower ignition leads against the crankcase, the housing and the C172P mount isolators.
    Check("d2j-lower-leads", (PY, "scripts/check_d2j_lower_leads.py", "--json", "{out}/d2j_lower_leads.json"), "cad",
          shard="d2j-sump-interface"),
    # The O-320-D2J standalone engine: sump and carburetor fit against the crankcase, then the full assembly gates.
    Check("d2j-sump-interface", (PY, "scripts/check_o320_sump_interface.py", "{out}/d2j_sump_interface"), "cad",
          shard="d2j-sump-interface"),
    # Every other engine's full assembly, from its registry entry.
    *(_full_assembly(engine_id) for engine_id in ENGINES if engine_id != "lycoming_o320_h2ad"),
    # One harness audit for every engine (issue #116): each lead against the others, the engine, the installation and
    # the exhaust, its bend radius and its stations. Known failures are listed in the script and may only shrink.
    # Each runs in the job of its engine, whose parts it needs.
    Check("harness-audit-d2j", (PY, "scripts/check_harness_audit.py", "--engine", "o320-d2j", "--json",
                                "{out}/harness_audit_d2j.json"), "cad", timeout=2400, shard="o320-engines",
          engines=("lycoming_o320_d2j",)),
    # The same leads past the fuel pump, which the D2J does not carry.
    Check("harness-audit-e2d", (PY, "scripts/check_harness_audit.py", "--engine", "o320-e2d", "--json",
                                "{out}/harness_audit_e2d.json"), "cad", timeout=2400, shard="o320-engines"),
    Check("harness-audit-io320", (PY, "scripts/check_harness_audit.py", "--engine", "io320-b1a", "--json",
                                  "{out}/harness_audit_io320.json"), "cad", timeout=2400, shard="io320-full-assembly",
          engines=("lycoming_io320_b1a",)),
    Check("c172p-part2-plumbing-exhaust", (PY, "scripts/check_c172p_part2_plumbing_exhaust.py", "--out", "{out}/c172p_part2"), "cad", shard="c172p-part2",
          engines=("lycoming_o320_d2j",)),
    Check("c172p-engine-accessories", (PY, "scripts/check_c172p_engine_accessories.py", "--out", "{out}/c172p_accessories"), "cad",
          shard="c172p-part2", engines=("lycoming_o320_d2j",)),
    # A part of an installation that states no role would otherwise only stop the bake, after the merge.
    Check("c172p-part-roles", (PY, "scripts/check_installation_roles.py", "c172p-o320-d2j-installation"), "cad", shard="c172p-livery"),
    Check("pa30-part-roles", (PY, "scripts/check_installation_roles.py", "pa30-io320-b1a-left"), "cad", shard="c172p-livery"),
    Check("c172p-cowl-shape", (PY, "scripts/check_c172p_cowl_shape.py", "--out", "{out}/c172p_cowl_shape"), "cad", shard="c172p-part2"),
    Check("c172p-livery", (PY, "scripts/check_c172p_livery.py", "{out}/c172p_livery.json"), "cad", shard="c172p-livery"),
    Check("web-export-smoke", (PY, "scripts/export_web_smoke.py", "--out", "{out}/web_export"), "node"),
    Check("motion-inspector", (PY, "scripts/check_motion_inspector.py"), "node"),
    Check("tappet-pushrod-fit", (PY, "scripts/check_tappet_pushrod_fit.py", "--output", "{out}/tappet_pushrod_fit.json"), "cad"),
    Check(
        "build-cylinder-assembly",
        (PY, "scripts/smoke_build.py", "engines.lycoming_io320_b1a.subassemblies.cylinder_assembly", "build_cylinder_assembly"),
        "cad",
    ),
    Check(
        "build-accessory-housing",
        (PY, "scripts/smoke_build.py", "engines.lycoming_io320_b1a.subassemblies.oil_sump_accessory", "build_accessory_housing"),
        "cad",
    ),
    # Report only: lists the O-320-D2J parts a change moved or reshaped against the committed baseline. Never fails.
    Check("change-report", (PY, "scripts/change_report.py", "--out", "{out}/change_report"), "cad", timeout=2400,
          shard="change-report", engines=("lycoming_o320_d2j",)),
)


SHARDS: tuple[str, ...] = tuple(dict.fromkeys(c.shard for c in CHECKS))

# Path-scoped runs (see the module docstring). NO_CAD matches the files no check reads; keep it in step with the
# `scope` job in .github/workflows/ci.yml. GLOBAL_TRIGGERS run every check whenever they change.
NO_CAD = re.compile(r"(\.md$|^docs/|^\.devcontainer/|^\.github/ISSUE_TEMPLATE/|^\.github/workflows/(preview-lab|stage-preview-assets|bake-preview-models)\.yml$|^preview-lab/|^scripts/generate_status\.py$|^references/register\.json$|(^|/)drive_manifest\.json$)")
GLOBAL_TRIGGERS = ("requirements.lock", "requirements.in", ".python-version", ".github/", "tools/", "scripts/ci_checks.py")
PACKAGES = ("core", "families", "components", "engines", "powerplants", "accessories", "scripts")
MODULE_NAME = re.compile(r"^(%s)(\.[A-Za-z_][A-Za-z0-9_]*)+$" % "|".join(PACKAGES))


def _module_files(name: str) -> list[Path]:
    """Repository files that importing `name` executes: each package __init__ on the way and the module itself."""
    parts = name.split(".")
    if parts[0] not in PACKAGES:
        # Several scripts put scripts/ on sys.path and import a sibling by its bare name (`from export_web import ...`).
        sibling = SCRIPTS / f"{parts[0]}.py"
        return [sibling] if sibling.is_file() else []
    files = []
    for i in range(1, len(parts) + 1):
        base = ROOT.joinpath(*parts[:i])
        for candidate in (base / "__init__.py", base.with_suffix(".py")):
            if candidate.is_file():
                files.append(candidate)
    return files


@functools.lru_cache(maxsize=None)  # the checks' closures share most of their files
def _imported_names(path: Path) -> set[str]:
    rel = path.relative_to(ROOT).with_suffix("")
    package = list(rel.parts[:-1])  # the package a relative import starts from, for a module and an __init__ alike
    names: set[str] = set()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
    except (SyntaxError, UnicodeDecodeError):
        return names
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                anchor_parts = package[: len(package) - (node.level - 1)] if node.level > 1 else package
                base = ".".join([*anchor_parts, *([base] if base else [])])
            if base:
                names.add(base)
                names.update(f"{base}.{alias.name}" for alias in node.names if alias.name != "*")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and MODULE_NAME.match(node.value):
            names.add(node.value)  # importlib.import_module("engines....") and module names passed as arguments
    return names


@functools.lru_cache(maxsize=None)
def check_closure(check: Check) -> frozenset[Path]:
    """Every repository .py file the check can import: static analysis of its entry points, and the modules the engine
    registry imports by a computed name, which that analysis cannot see (`variants.LOADED_BY_NAME`)."""
    from families.lycoming_parallel_valve import variants

    todo: list[Path] = []
    argv = list(check.argv)
    for i, part in enumerate(argv):
        if part.endswith(".py") and (ROOT / part).is_file():
            todo.append(ROOT / part)
        elif MODULE_NAME.match(part) or (i > 0 and argv[i - 1] == "-m" and part in PACKAGES):
            todo += _module_files(part)
            main = ROOT.joinpath(*part.split("."), "__main__.py")
            if main.is_file():
                todo.append(main)
    seen: set[Path] = set()
    while todo:
        path = todo.pop()
        if path in seen:
            continue
        seen.add(path)
        for name in _imported_names(path):
            todo += _module_files(name)
        if path == Path(variants.__file__):
            named = check.argv if check.engines is None else check.engines
            for name in variants.modules_loaded_for(named) if named else ():
                todo += _module_files(name)
        elif path == SCRIPTS / "all_engines.py" and check.engines is None:  # it loads the other families' engines
            for e in ENGINES.values():
                if e.engine_id not in variants.VARIANTS:
                    todo += _module_files(e.assembly_module)
    return frozenset(seen)


def engines_followed(check: Check) -> list[str]:
    """The registered engines whose modules loaded by name are all in the check's closure."""
    from families.lycoming_parallel_valve import variants

    closure = check_closure(check)
    return [engine_id for engine_id, v in variants.VARIANTS.items()
            if all(file in closure for module in v.loaded_modules for file in _module_files(module))]


def _anchor(f: str) -> Path | None:
    """The folder whose modules may read the data file `f`: its project folder (engines/<engine>, powerplants/
    <installation>, ...) or its top-level package. None when no module sits there: any check might read it."""
    parts = Path(f).parts
    nested = parts[0] in ("engines", "powerplants", "families", "components", "accessories") and len(parts) > 2
    anchor = ROOT.joinpath(*parts[:2]) if nested else ROOT / parts[0]
    return anchor if len(parts) > 1 and anchor.is_dir() and any(anchor.rglob("*.py")) else None


def _is_global(f: str) -> bool:
    return any(f == g or f.startswith(g) for g in GLOBAL_TRIGGERS)


@functools.lru_cache(maxsize=None)
def _data_files() -> dict[Path | None, tuple[str, ...]]:
    """The tracked files a check may read beside its modules, by `_anchor`; None: files every check depends on."""
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    out: dict[Path | None, list[str]] = {None: []}
    anchors: dict[Path, Path | None] = {}
    for f in filter(None, listed.split("\0")):
        if NO_CAD.search(f) or (f.endswith(".py") and not _is_global(f)):
            continue
        folder = Path(f).parent
        if folder not in anchors:
            anchors[folder] = _anchor(f)
        out.setdefault(None if _is_global(f) else anchors[folder], []).append(f)
    return {anchor: tuple(files) for anchor, files in out.items()}


@functools.lru_cache(maxsize=None)
def _content(f: str) -> str:
    path = ROOT / f
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"


def inputs_key(check: Check) -> str:
    """The hash of every file `affected_checks` says the check can read, by path and content, and of its command."""
    closure = check_closure(check)
    folders = {parent for p in closure for parent in p.parents}
    files = {p.relative_to(ROOT).as_posix() for p in closure}
    files.update(f for anchor, held in _data_files().items() if anchor is None or anchor in folders for f in held)
    text = json.dumps([check.argv, check.expect, [[f, _content(f)] for f in sorted(files)]])
    return hashlib.sha256(text.encode()).hexdigest()


def already_passed(path: Path | None) -> set[str]:
    """Names of the CAD checks that passed before on the files as they are now. An unreadable record counts as none."""
    try:
        record = json.loads(path.read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return set()
    return {c.name for c in CHECKS if c.kind != "fast" and record.get(c.name) and inputs_key(c) in record[c.name]}


KEYS_KEPT = 30  # inputs remembered for each check, newest last


def remember_passed(results: list[dict], path: Path) -> None:
    """Add the inputs of the checks that passed to the record at `path`."""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        record = {}
    for r in results:
        if r["outcome"] == "pass" and r.get("inputs"):
            record[r["name"]] = [*(k for k in record.get(r["name"], []) if k != r["inputs"]), r["inputs"]][-KEYS_KEPT:]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({c.name: record[c.name] for c in CHECKS if c.name in record}, indent=1) + "\n", encoding="utf-8")


def affected_checks(changed: list[str]) -> set[str] | None:
    """Names of the checks a change can reach, or None when every check must run."""
    relevant = [f.strip() for f in changed if f.strip() and not NO_CAD.search(f.strip())]
    if any(map(_is_global, relevant)):
        return None
    closures = {c.name: check_closure(c) for c in CHECKS}
    hit = {c.name for c in CHECKS if c.kind == "fast"} if relevant else set()
    for f in relevant:
        path = ROOT / f
        if f.endswith(".py"):
            if not path.is_file():
                return None  # deleted or renamed: an unchanged importer may now be broken
            hit.update(name for name, files in closures.items() if path in files)
        else:
            anchor = _anchor(f)
            if anchor is None:
                return None
            hit.update(name for name, files in closures.items() if any(anchor in p.parents for p in files))
    return hit


def read_changed(path: Path | None) -> set[str] | None:
    return None if path is None else affected_checks(path.read_text(encoding="utf-8").splitlines())


def toolchain() -> dict[str, str | None]:
    def version(name: str) -> str | None:
        try:
            return metadata.version(name)
        except metadata.PackageNotFoundError:
            return None

    return {
        "python": platform.python_version(),
        "cad": version("cad"),
        "build123d": version("build123d"),
        "cadquery-ocp-novtk": version("cadquery-ocp-novtk"),
        "platform": platform.platform(),
    }


def cad_available() -> bool:
    return toolchain()["cad"] is not None and toolchain()["build123d"] is not None


def ensure_cad_server() -> None:
    """The @model builds need the cad server. Starting it when it is already running is harmless."""
    beside = Path(sys.executable).parent / "cad"  # the venv's own CLI, when the venv is not activated
    cad = str(beside) if beside.is_file() else shutil.which("cad")
    if cad is None:
        return
    subprocess.run([cad, "server", "start"], cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)


def run_check(check: Check, out: Path) -> dict:
    argv = [part.format(out=out) for part in check.argv]
    inputs = inputs_key(check) if check.kind != "fast" else None  # before the check runs: what it was given
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH", "")]))}
    if check.kind != "fast":  # the fast checks always run, so nothing they load can be missed
        from families.lycoming_parallel_valve.variants import CHECK_ENGINES

        env[CHECK_ENGINES] = ",".join(engines_followed(check))
    started = time.monotonic()
    try:
        proc = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True, timeout=check.timeout, check=False)
        code, text = proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except subprocess.TimeoutExpired:
        code, text = 124, f"timed out after {check.timeout} s"
    seconds = round(time.monotonic() - started, 1)
    passed = code == 0
    if check.expect == "pass":
        outcome = "pass" if passed else "FAIL"
    else:
        outcome = "XPASS" if passed else "known-fail"
    lines = [line for line in text.strip().splitlines() if line.strip() and not line.startswith(("  view:", "took "))]
    return {
        "name": check.name,
        "kind": check.kind,
        "expect": check.expect,
        "outcome": outcome,
        "exit_code": code,
        "seconds": seconds,
        "inputs": inputs,
        "reason": check.reason,
        "detail": "\n".join(lines[-8:] if outcome == "pass" else lines[-40:]),  # an exploded view names every clash
    }


def select(args: argparse.Namespace) -> list[Check]:
    chosen = [c for c in CHECKS if (not args.only or c.name in args.only)]
    unknown = set(args.only or ()) - {c.name for c in CHECKS}
    if unknown:
        sys.exit(f"Unknown check(s): {', '.join(sorted(unknown))}. Use --list.")
    if args.shard:
        if args.shard not in SHARDS:
            sys.exit(f"Unknown shard {args.shard!r}. Shards: {', '.join(SHARDS)}.")
        chosen = [c for c in chosen if c.shard == args.shard]
    if args.fast:
        chosen = [c for c in chosen if c.kind == "fast"]
    return chosen


def unaffected_result(check: Check, passed: set[str] = frozenset()) -> dict:
    why = "passed before on the same inputs (--passed)" if check.name in passed else "not reachable from the changed files (--changed)"
    return {"name": check.name, "kind": check.kind, "expect": check.expect, "outcome": "unaffected", "exit_code": None,
            "seconds": 0.0, "reason": check.reason, "detail": why}


def merge(paths: list[Path], out: Path, require_all: bool, record: Path | None = None) -> int:
    """Combine shard results into one ci-results.json, in CHECKS order. Every check must appear exactly once."""
    documents = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    seen: dict[str, list[dict]] = {}
    for doc in documents:
        if doc.get("schema") != SCHEMA:
            sys.exit(f"Not a {SCHEMA} document: {doc.get('schema')!r}")
        for r in doc["checks"]:
            seen.setdefault(r["name"], []).append(r)
    problems = [f"{name} ran {len(rs)} times" for name, rs in seen.items() if len(rs) > 1]
    problems += [f"{c.name} (shard {c.shard}) has no result" for c in CHECKS if c.name not in seen]
    problems += [f"{name} is not a known check" for name in seen if name not in {c.name for c in CHECKS}]
    # The runner pool mixes kernel builds, so `platform` may differ between identical installs: record each one,
    # but require Python and every package version to match.
    ran = [d for d in documents if not d.get("scope_only")] or documents
    toolchains = {json.dumps({k: v for k, v in d["toolchain"].items() if k != "platform"}, sort_keys=True) for d in ran}
    if len(toolchains) > 1:
        problems.append(f"the shards ran on different toolchains: {sorted(toolchains)}")
    platforms = sorted({d["toolchain"].get("platform") for d in ran if d["toolchain"].get("platform")})
    results = [seen[c.name][0] for c in CHECKS if c.name in seen]
    if record:
        remember_passed(results, record)
    bad = [r for r in results if r["outcome"] in ("FAIL", "XPASS") or (require_all and r["outcome"] == "SKIPPED")]
    passed = not bad and not problems and all(d["passed"] for d in documents)
    out.mkdir(parents=True, exist_ok=True)
    merged_toolchain = dict(ran[0]["toolchain"]) if documents else toolchain()
    if len(platforms) > 1:
        merged_toolchain["platforms"] = platforms
    document = {"schema": SCHEMA, "toolchain": merged_toolchain, "passed": passed, "checks": results}
    if problems:
        document["merge_problems"] = problems
    (out / "ci-results.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    for r in results:
        print(f"  {r['outcome']:11s} {r['name']} ({r['seconds']} s)")
    for problem in problems:
        print(f"  MERGE       {problem}")
    print(f"\n{'PASSED' if passed else 'FAILED'}: merged {len(documents)} shard(s)  ->  {out / 'ci-results.json'}")
    return 0 if passed else 1


def plan(affected: set[str] | None, passed: set[str], out: Path) -> int:
    """The CAD matrix for a change: the shards with an affected CAD check. The unaffected checks of the other shards
    are written to <out>/ci-results.json (scope_only) so the merge still sees every check exactly once."""
    cad_checks = [c for c in CHECKS if c.kind != "fast"]
    if affected is None and not passed:
        shards, skipped = list(SHARDS), []
    else:
        shards = [s for s in SHARDS if any(c.shard == s and c.name not in passed and (affected is None or c.name in affected)
                                           for c in cad_checks)]
        skipped = [c for c in CHECKS if c.shard not in shards]
    out.mkdir(parents=True, exist_ok=True)
    document = {"schema": SCHEMA, "toolchain": toolchain(), "passed": True, "scope_only": True,
                "checks": [unaffected_result(c, passed) for c in skipped]}
    (out / "ci-results.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"cad": bool(shards), "shards": shards, "unaffected": [c.name for c in skipped]}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fast", action="store_true", help="only the checks that need no CAD runtime")
    parser.add_argument("--only", action="append", metavar="NAME", help="run just this check (repeatable)")
    parser.add_argument("--list", action="store_true", help="list the checks and exit")
    parser.add_argument("--shard", metavar="NAME", help="run only the checks in this CI shard")
    parser.add_argument("--list-shards", action="store_true", help="print the shard names as a JSON list and exit")
    parser.add_argument("--merge", nargs="+", type=Path, metavar="RESULTS", help="merge shard ci-results.json files into --out")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "ci", help="directory for outputs and ci-results.json")
    parser.add_argument("--require-all", action="store_true", help="a check that cannot run (missing toolchain) fails instead of being skipped")
    parser.add_argument("--changed", type=Path, metavar="FILE", help="file listing the changed paths: run only the checks they can reach")
    parser.add_argument("--passed", type=Path, metavar="FILE", help="record of the inputs each check passed on: skip a check "
                        "whose inputs are in it, or with --merge add the checks that passed")
    parser.add_argument("--plan", action="store_true", help="with --changed: print the CAD plan as JSON and write the unaffected shards' results")
    args = parser.parse_args()

    if args.list:
        for c in CHECKS:
            print(f"{c.name:26s} {c.kind:5s} {c.shard:16s} {c.expect:10s} {c.reason}")
        return 0
    if args.list_shards:
        print(json.dumps(list(SHARDS)))
        return 0
    if args.merge:
        return merge(args.merge, args.out.resolve(), args.require_all, args.passed)
    if args.plan:
        return plan(read_changed(args.changed), already_passed(args.passed), args.out.resolve())

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    checks = select(args)
    affected, passed = read_changed(args.changed), already_passed(args.passed)
    skipped = [c for c in checks if c.name in passed or (affected is not None and c.name not in affected)]
    results: list[dict] = [unaffected_result(c, passed) for c in skipped]
    for r in results:
        print(f"  unaffected  {r['name']}: {r['detail']}", flush=True)
    checks = [c for c in checks if c not in skipped]
    server_started = False
    for check in checks:
        missing = None
        if check.kind in ("cad", "node") and not cad_available():
            missing = "cad / build123d are not installed (install requirements.lock)"
        elif check.kind == "node" and not WEB_EXPORT_MODULES.exists():
            missing = "tools/web-export is not installed (run: npm ci --prefix tools/web-export)"
        if missing:
            results.append({"name": check.name, "kind": check.kind, "expect": check.expect, "outcome": "SKIPPED",
                            "exit_code": None, "seconds": 0.0, "reason": check.reason, "detail": missing})
            print(f"  SKIPPED     {check.name}: {missing}", flush=True)
            continue
        if check.kind in ("cad", "node") and not server_started:
            ensure_cad_server()
            server_started = True
        result = run_check(check, out)
        results.append(result)
        print(f"  {result['outcome']:11s} {check.name} ({result['seconds']} s)", flush=True)
        if result["outcome"] in ("FAIL", "XPASS"):
            print("\n".join("      " + line for line in result["detail"].splitlines()), flush=True)
        if result["outcome"] == "XPASS":
            print(f"      {check.name} is marked known_fail but now passes: change it to expect='pass' in scripts/ci_checks.py.", flush=True)

    bad = [r for r in results if r["outcome"] in ("FAIL", "XPASS") or (args.require_all and r["outcome"] == "SKIPPED")]
    document = {"schema": SCHEMA, "toolchain": toolchain(), "passed": not bad, "checks": results}
    (out / "ci-results.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    counts = {o: sum(1 for r in results if r["outcome"] == o) for o in sorted({r["outcome"] for r in results})}
    print(f"\n{'PASSED' if not bad else 'FAILED'}: {counts}  ->  {out / 'ci-results.json'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
