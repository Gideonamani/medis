"""Check that imports go one way: a folder may import the ones below it, never one above (issue #432).

    python scripts/check_layers.py                # against scripts/layer_exceptions.json
    python scripts/check_layers.py --base HEAD~1  # and that the list did not grow since another commit

    scripts, tools   checks, bakes and renders: may import anything; nothing below may import them
    powerplants      an engine installed in one airframe
    engines          one engine
    components       the part catalogues
    families         what engines of one architecture share      accessories   parts bolted to many engines
    core             what every design uses

`families` and `accessories` are side by side: neither imports the other. Inside `families` and `engines` one package
never imports another, and inside `powerplants` one installation never imports another; the shared modules at the top of
`powerplants` import no installation. An engine that needs another engine's part needs that part moved down to the
family, or to `core` when no engine is in it.

Imports are read from the source, at any depth, function bodies and `import_module("...")` included. A module loaded by
a computed name cannot be followed, so it counts as a break under the name `(computed)`. Files opened by path and
numbers copied by hand are not imports and are not seen.

`scripts/layer_exceptions.json` lists the imports that break the rule, each with its reason. It only gets shorter: an
entry that is no longer needed fails the check, and so does a list with more entries of a kind (engines -> powerplants,
say) than the base commit has: `--base`, or PART_VERSIONS_BASE, else origin/main. Plain Python: it runs in the fast checks.
"""

from __future__ import annotations

import argparse
import ast
import os
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

EXCEPTIONS = REPO / "scripts" / "layer_exceptions.json"
COMPUTED = "(computed)"
MAY_IMPORT: dict[str, set[str]] = {
    "core": set(),
    "families": {"core"},
    "accessories": {"core"},
    "components": {"core", "families", "accessories"},
    "engines": {"core", "families", "accessories", "components"},
    "powerplants": {"core", "families", "accessories", "components", "engines"},
}
ABOVE_ALL = {"scripts", "tools"}
SEPARATE = {"families", "engines", "powerplants"}  # one package of these does not import another

Breaks = dict[str, set[str]]  # file -> the modules it should not import


def imported(tree: ast.AST, rel: str, root: Path = REPO) -> set[str]:
    """Every module an import in the file names: `from a.b import c` names `a.b.c` when `a/b` is a folder, else `a.b`."""
    package = Path(rel).parent.parts
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            up = package[:len(package) - node.level + 1] if node.level else ()
            base = ".".join([*up, *([node.module] if node.module else [])])
            folder = base and root.joinpath(*base.split(".")).is_dir()
            out.update(f"{base}.{alias.name}" for alias in node.names) if folder else out.add(base)
        elif isinstance(node, ast.Call) and node.args:
            called = getattr(node.func, "attr", getattr(node.func, "id", None))
            if called in ("import_module", "run_module", "__import__"):
                name = node.args[0]
                out.add(name.value if isinstance(name, ast.Constant) and isinstance(name.value, str) else COMPUTED)
    return out


def allowed(rel: str, module: str, packages: set[str]) -> bool:
    """May the file import the module? ``packages`` holds the folders of the SEPARATE layers, as `engines.x`."""
    if module == COMPUTED:
        return False
    own, target = rel.split("/")[0], module.split(".")[0]
    if target in ABOVE_ALL:
        return False
    if target not in MAY_IMPORT:
        return True  # the standard library or an installed package
    if target != own:
        return target in MAY_IMPORT[own]
    package = ".".join(module.split(".")[:2])
    return own not in SEPARATE or package not in packages or package == ".".join(rel.split("/")[:2])


def breaks(root: Path = REPO) -> Breaks:
    packages = {f"{layer}.{p.name}" for layer in SEPARATE for p in (root / layer).glob("*") if p.is_dir()}
    found: Breaks = {}
    for layer in MAY_IMPORT:
        for path in sorted((root / layer).rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            wrong = {m for m in imported(ast.parse(path.read_text(encoding="utf-8")), rel, root)
                     if not allowed(rel, m, packages)}
            if wrong:
                found[rel] = wrong
    return found


def kinds(listed: dict[str, dict[str, str]]) -> Counter:
    """How many entries go from each layer to each other layer."""
    return Counter(f"{rel.split('/')[0]} -> {module.split('.')[0]}" for rel, modules in listed.items() for module in modules)


def problems(found: Breaks, listed: dict[str, dict[str, str]], base: dict[str, dict[str, str]] | None) -> list[str]:
    out = [f"{rel} imports {module}, which is not below it (docs/CONTRIBUTING.md, \"Which folder may import which\")"
           for rel in sorted(found) for module in sorted(found[rel] - set(listed.get(rel, {})))]
    out += [f"{rel}: {module} is listed in {EXCEPTIONS.name} but no longer imported; delete the entry"
            for rel in sorted(listed) for module in sorted(set(listed[rel]) - found.get(rel, set()))]
    out += [f"{rel}: {module} is listed without a reason"
            for rel in sorted(listed) for module, why in sorted(listed[rel].items()) if not str(why).strip()]
    if base is not None:
        before = kinds(base)
        out += [f"{EXCEPTIONS.name}: {n} entries for {kind}, {before[kind]} on the base commit; the list only gets shorter"
                for kind, n in sorted(kinds(listed).items()) if n > before[kind]]
    return out


def main() -> int:
    import json

    from scripts.check_part_versions import _git_show, _ref_exists

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=os.environ.get("PART_VERSIONS_BASE") or None)
    args = ap.parse_args()
    ref = args.base or "origin/main"
    if args.base and not _ref_exists(ref):
        print(f"base commit {ref} not found")
        return 1
    base = _git_show(ref, EXCEPTIONS) if _ref_exists(ref) else None
    listed = json.loads(EXCEPTIONS.read_text(encoding="utf-8"))
    wrong = problems(breaks(), listed, base)
    for line in wrong:
        print(line)
    print(f"{sum(map(len, listed.values()))} listed exceptions: "
          + ", ".join(f"{kind} {n}" for kind, n in sorted(kinds(listed).items())))
    print(f"compared with {ref}" if base is not None else f"no exception list on {ref} to compare with")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
