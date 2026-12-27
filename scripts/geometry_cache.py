"""Reuse built solids across check runs when nothing they were built from has changed.

A check that needs geometry it does not test (the engine a propeller bolts to, say) can spend minutes rebuilding it.
``cached_parts`` builds it once, writes each solid as BREP with its class, label, colour, finish, role and face paint, and on the next run loads
it instead, provided every input is byte-for-byte the same. The inputs are what the builder can reach:

* the source of the builder and of every function in its own file that it calls, wrapped ones (``@memo``,
  ``lru_cache``) included, and the value of every constant of that file they read; a name its file binds any other way
  puts the whole file in the key, with the import closure below, since anything the file imports may have made it;
* every repository module the builder's file imports for them (top-level imports of a name they use, and imports
  inside their bodies), with the whole static import closure of each: every module those import, at any depth and
  from inside function bodies too, and the packages' ``__init__`` files;
* the modules the engine registry imports by a computed name (`variants.LOADED_BY_NAME`), when the builder can reach
  the registry: those of the engine its arguments name, or of every engine when they name none;
* ``requirements.lock``, the Python version, this file, the entry's name and the build arguments.

Python sources are the inputs: a builder that read a data file would need the file in its key, and none of the
engine builders does (they make their geometry in code). The inputs are compared again on every load, so a stale entry
is never returned: it misses and is rebuilt. Loaded solids are checked (valid, same solid count, volume and bounding
box as stored) before use. ``CAD_GEOMETRY_CACHE=0`` disables the cache and ``CAD_GEOMETRY_CACHE_DIR`` moves it (default
``.cache/cad-geometry``; CI keeps it in ``actions/cache``).

A builder can be made of parts other engines have too: it says so with `core.shared_parts.shared`. Those parts, and
every group a preview bake stores (`bake_group`), are kept under the builder that makes them and the exact values it
was given (`shared_part`), so an engine whose crankcase datums equal another's loads that crankcase, and an engine
whose datums differ cannot: the values are in the key. An engine's name is there only when it is an argument.
"""

from __future__ import annotations

import ast
import fcntl
import functools
import hashlib
import importlib.util
import inspect
import json
import os
import platform
import re
import shutil
import sys
import textwrap
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Callable

import build123d as bd
import OCP

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.boolean_guard import guarded  # noqa: E402
from core.shared_parts import describe, functions_in, sharing  # noqa: E402
from families.lycoming_parallel_valve import variants  # noqa: E402

FORMAT = 4  # 4: entries record each solid's finish and per-face paint (issue #329)
# Builders return Solid, Part and Part subclasses (Cylinder, Box, ...). Each shape is stored as the first of these base
# classes it is an instance of and restored as that class; the checks use only the methods these provide.
KINDS = {"Solid": bd.Solid, "Part": bd.Part, "Compound": bd.Compound}
_SKIP = (".venv", "node_modules", ".cache", "build")
_TOL = 1e-6


def _kind(shape) -> str | None:
    return next((name for name, cls in KINDS.items() if isinstance(shape, cls)), None)


def cache_dir() -> Path:
    return Path(os.environ.get("CAD_GEOMETRY_CACHE_DIR", ROOT / ".cache" / "cad-geometry"))


def enabled() -> bool:
    return os.environ.get("CAD_GEOMETRY_CACHE", "1") != "0"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rel(path: Path) -> str | None:
    """ROOT-relative posix path of a repository source, or None outside it (the standard library, site-packages)."""
    try:
        rel = path.resolve().relative_to(ROOT)
    except ValueError:
        return None
    return None if rel.parts[0] in _SKIP else rel.as_posix()


def _module_file(name: str) -> str | None:
    """The repository file of module ``name`` (its ``__init__.py`` for a package), or None."""
    return _found_module_file(name, ROOT, tuple(sys.path))


@functools.lru_cache(maxsize=None)
def _found_module_file(name: str, root: Path, search_path: tuple[str, ...]) -> str | None:
    """Looked up once per process (and search path, which `find_spec` reads): the groups of one engine ask for the same few
    hundred modules tens of thousands of times."""
    path = root.joinpath(*name.split("."))
    for candidate in (path.with_suffix(".py"), path / "__init__.py"):
        if candidate.is_file():
            return _rel(candidate)
    if name.split(".")[0] in {p.name for p in root.iterdir() if p.is_dir()}:
        return None  # a repository package name that is not a module file (a missing optional import)
    try:
        spec = importlib.util.find_spec(name)
    except (ImportError, ValueError):
        return None
    return _rel(Path(spec.origin)) if spec and spec.origin and spec.origin.endswith(".py") else None


def _module_name(rel: str) -> str:
    parts = rel[:-3].split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _imported(node: ast.AST, package: str) -> list[str]:
    """Absolute module names an import statement may load: the module, and ``module.name`` for submodules."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom):
        base = node.module or ""
        if node.level:
            parent = package.split(".")[: len(package.split(".")) - node.level + 1] if package else []
            base = ".".join([*parent, base] if base else parent)
        return [base, *(f"{base}.{alias.name}" for alias in node.names if alias.name != "*")]
    if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
        # importlib.import_module("accessories....") in the modules that stand in for one that moved
        called = getattr(node.func, "attr", getattr(node.func, "id", None))
        if called in ("import_module", "run_module") and isinstance(node.args[0].value, str):
            return [node.args[0].value]
    return []


@functools.lru_cache(maxsize=None)
def _imports_of(source: str, package: str) -> tuple[str, ...]:
    """Every module name the text of a file may import, remembered by that text."""
    return tuple(dict.fromkeys(name for node in ast.walk(ast.parse(source)) for name in _imported(node, package)))


def _closure(modules: set[str]) -> set[str]:
    """Repository files reachable from ``modules`` by static imports at any depth, with their packages' __init__."""
    files: set[str] = set()
    todo = list(modules)
    while todo:
        name = todo.pop()
        parts = name.split(".")
        for k in range(1, len(parts) + 1):
            rel = _module_file(".".join(parts[:k]))
            if rel is None or rel in files:
                continue
            files.add(rel)
            package = _module_name(rel) if rel.endswith("__init__.py") else _module_name(rel).rpartition(".")[0]
            todo.extend(_imports_of((ROOT / rel).read_text(encoding="utf-8"), package))
    return files


def _simple(value) -> bool:
    if isinstance(value, (int, float, str, bool, bytes, type(None))):
        return True
    return isinstance(value, (tuple, frozenset)) and all(_simple(v) for v in value)


def _bindings(tree: ast.Module, package: str) -> dict[str, list[str]]:
    """Top-level names a file binds by import, with the modules each may come from."""
    out: dict[str, list[str]] = {}
    for node in tree.body:
        for alias in getattr(node, "names", []) if isinstance(node, (ast.Import, ast.ImportFrom)) else []:
            bound = alias.asname or alias.name.split(".")[0]
            if isinstance(node, ast.Import):
                # Both import pump.rotor and import pump.vanes bind pump.
                out.setdefault(bound, []).append(alias.name)
            else:
                base = _imported(node, package)[0]
                out.setdefault(bound, []).extend([base, f"{base}.{alias.name}"])
    return out


def _dependencies(build: Callable) -> tuple[dict[str, str], set[str]]:
    """What ``build`` can reach: {description: source or value} for its own file's functions and constants, and the
    repository files of every module it uses, with their import closures."""
    own: dict[str, str] = {}
    modules: set[str] = set()
    whole: set[str] = set()
    trees: dict[str, tuple[ast.Module, str]] = {}
    seen: set[int] = set()

    def visit(fn) -> None:
        fn = inspect.unwrap(fn)
        if id(fn) in seen:
            return
        seen.add(id(fn))
        file = inspect.getsourcefile(fn)
        rel = _rel(Path(file)) if file else None
        if rel is None:
            raise TypeError(f"{fn!r}: the geometry cache needs a builder defined in this repository")
        if rel not in trees:
            trees[rel] = (ast.parse((ROOT / rel).read_text(encoding="utf-8")), _module_name(rel).rpartition(".")[0])
        tree, package = trees[rel]
        source = textwrap.dedent(inspect.getsource(fn))
        own[f"{rel}::{fn.__qualname__}"] = source
        for node in ast.walk(ast.parse(source)):
            modules.update(_imported(node, package))
        bound = _bindings(tree, package)
        refs = inspect.getclosurevars(fn)
        for name, value in {**refs.globals, **refs.nonlocals}.items():
            if name in bound:
                modules.update(bound[name])
            elif inspect.isfunction(called := inspect.unwrap(value) if callable(value) else None) \
                    and inspect.getsourcefile(called) == file:
                visit(called)
            elif _simple(value):
                own[f"{rel}::{fn.__qualname__}:{name}"] = repr(value)
            else:  # a class or object the file makes itself, perhaps from what it imports: key on the whole file and that
                whole.add(rel)

    visit(build)
    files = _closure(modules | {_module_name(rel) for rel in whole}) | whole
    return own, files


def _inputs(build: Callable, args: tuple | None) -> tuple[dict[str, str], set[str]]:
    """`_dependencies`, with the engine modules this call can load by a computed name (module docstring). ``args`` is
    None for a function whose arguments are not known: it may load any engine."""
    own, files = _dependencies(build)
    if _rel(Path(variants.__file__)) in files:
        names = []
        if args is not None:
            call = inspect.signature(build).bind(*args)
            call.apply_defaults()
            names = call.arguments.values()
        files = files | _closure(set(variants.modules_loaded_for(names)))
    return own, files


def _fixed_inputs(name: str, args: tuple) -> dict:
    return {
        "format": FORMAT,
        "name": name,
        "args": repr(args),
        "python": platform.python_version(),
        "build123d": bd.__version__,
        "ocp": OCP.__version__,
        "requirements.lock": _sha(ROOT / "requirements.lock"),
        "geometry_cache.py": _sha(Path(__file__)),
        "boolean_guard.py": _sha(Path(__file__).resolve().parents[1] / "core" / "boolean_guard.py"),
    }


def _inputs_match(manifest: dict, name: str, args: tuple, own: dict[str, str]) -> str | None:
    """None when every recorded input is unchanged, else the first difference."""
    if manifest.get("fixed") != _fixed_inputs(name, args):
        return "toolchain, arguments or cache format changed"
    if manifest.get("own") != own:
        changed = sorted(set(own.items()) ^ set(manifest.get("own", {}).items()))
        return f"builder changed ({changed[0][0] if changed else 'functions'})"
    for rel, digest in manifest["sources"].items():
        path = ROOT / rel
        if not path.exists() or _sha(path) != digest:
            return f"{rel} changed"
    return None


def _box(solid: bd.Shape) -> list[float]:
    box = solid.bounding_box()
    return [*box.min, *box.max]


def _color(solid: bd.Shape) -> list[float] | None:
    color = getattr(solid, "color", None)
    return [float(v) for v in color] if color is not None else None


def _finish(solid: bd.Shape) -> str | None:
    """The named finish (`core.materials.style`) of a solid, stored so a reloaded solid exports the same material."""
    try:
        from core.materials import finish_of
    except ImportError:  # outside the repository's own packages
        return None
    return finish_of(solid)


def _role(solid: bd.Shape) -> str | None:
    """The part role its builder stated (`core.part_roles.with_role`)."""
    return getattr(solid, "part_role", None)


def _motion(solid: bd.Shape) -> str | None:
    """How the running engine moves it (`core.part_motion.with_motion`), if it does."""
    return getattr(solid, "part_motion", None)


def _face_paint(solid: bd.Shape) -> dict | None:
    """Per-face paint (`cad.build123d.paint`): colours and named finishes keyed by face ordinal. BREP keeps the face
    order, so the ordinals still name the same faces after a reload."""
    try:
        from cad.engine.kernel.memo import FACE_COLORS, FACE_MATERIALS
        from core.materials import finish_of
    except ImportError:
        return None
    colors = solid.__dict__.get(FACE_COLORS) or {}
    materials = solid.__dict__.get(FACE_MATERIALS) or {}
    if not colors and not materials:
        return None
    finishes = {}
    for ordinal, material in materials.items():
        name = finish_of(type("_Painted", (), {"material": material})())
        if name is None:
            raise TypeError(f"{solid.label}: face {ordinal} has a material that is not a core.materials finish")
        finishes[str(ordinal)] = name
    return {"colors": {str(k): [float(v) for v in rgba] for k, rgba in colors.items()}, "finishes": finishes}


def _restore_face_paint(solid: bd.Shape, paint: dict) -> None:
    from cad.engine.kernel.memo import FACE_COLORS, FACE_MATERIALS
    from core.materials import get_finish

    if paint.get("colors"):
        solid.__dict__[FACE_COLORS] = {int(k): tuple(v) for k, v in paint["colors"].items()}
    if paint.get("finishes"):
        solid.__dict__[FACE_MATERIALS] = {int(k): get_finish(v) for k, v in paint["finishes"].items()}


_held: set[Path] = set()


@contextmanager
def _alone(entry: Path):
    """One process at a time for `entry`. Of several that need a part nobody has stored, the first builds it and the
    others load it. A builder that asks for its own entry again already holds the lock."""
    lock = entry.with_name(entry.name + ".lock")
    if lock in _held:
        yield
        return
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)  # let go when the file closes, or when the process ends
        _held.add(lock)
        try:
            yield
        finally:
            _held.discard(lock)


def _store(entry: Path, groups: dict[str, list[bd.Shape]], name: str, args: tuple, own: dict[str, str],
           files: set[str], layout=None) -> None:
    tmp = entry.with_name(entry.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    records: dict[str, list[dict]] = {}
    for group, solids in groups.items():
        records[group] = []
        for k, solid in enumerate(solids):
            file = f"{group}-{k:03d}.brep"
            assert bd.export_brep(solid, tmp / file), f"could not write {file}"
            records[group].append({"file": file, "kind": _kind(solid), "label": solid.label,
                                   "color": _color(solid), "finish": _finish(solid), "paint": _face_paint(solid),
                                   "role": _role(solid), "motion": _motion(solid),
                                   "solids": len(solid.solids()), "volume": solid.volume,
                                   "valid": solid.is_valid,
                                   "box": _box(solid)})
    manifest = {"fixed": _fixed_inputs(name, args), "own": own, "sources": {rel: _sha(ROOT / rel) for rel in sorted(files)},
                "groups": records, "layout": layout}
    (tmp / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    shutil.rmtree(entry, ignore_errors=True)
    tmp.rename(entry)


def _load(entry: Path, manifest: dict) -> dict[str, list[bd.Shape]]:
    groups: dict[str, list[bd.Shape]] = {}
    for group, records in manifest["groups"].items():
        groups[group] = []
        for rec in records:
            solid = KINDS[rec["kind"]](bd.import_brep(entry / rec["file"]).wrapped)
            solid.label = rec["label"]
            if rec.get("finish"):
                from core.materials import get_finish

                solid.material = get_finish(rec["finish"])  # resets the colour, so the stored colour goes on after it
            if rec["color"] is not None:
                solid.color = bd.Color(*rec["color"])
            if rec.get("paint"):
                _restore_face_paint(solid, rec["paint"])
            if rec["role"] is not None:
                solid.part_role = rec["role"]
            if rec["motion"] is not None:
                solid.part_motion = rec["motion"]
            # it must reload as valid as it was built (a part built invalid stays a finding of the checks, not the cache)
            ok = solid.is_valid == rec.get("valid", True) and len(solid.solids()) == rec["solids"] and abs(solid.volume - rec["volume"]) <= _TOL * max(1.0, rec["volume"])
            ok = ok and all(abs(a - b) <= 1e-6 for a, b in zip(_box(solid), rec["box"]))
            if not ok:
                raise ValueError(f"{rec['file']} ({rec['label']}) did not reload as stored")
            groups[group].append(solid)
    return groups


def cached_list(name: str, build: Callable[..., list[bd.Shape]], *args, as_stored: bool = False) -> list[bd.Shape]:
    """``build(*args)`` -> [solids], reused from the cache when no input changed: `cached_parts` for a builder that
    returns a list."""
    return cached_parts(name, build, *args, as_list=True, as_stored=as_stored)["parts"]


def cached_parts(name: str, build: Callable[..., dict[str, list[bd.Shape]]], *args, as_list: bool = False,
                 as_stored: bool = False) -> dict[str, list[bd.Shape]]:
    """``build(*args)`` -> {group: [solids]}, reused from the cache when no input changed (module docstring).

    With ``as_list`` the builder returns a list, stored as the group ``parts``. With ``as_stored`` a miss returns the
    solids read back from the entry it just wrote, so a run sees the same BREP whether the cache hit or missed: a
    check that meshes the parts then meshes identical geometry on every run (`audit_mesh_cache.py`)."""
    if not enabled():
        return _cached_parts(name, build, *args, as_list=as_list)
    with _alone(cache_dir() / name):
        return _cached_parts(name, build, *args, as_list=as_list, as_stored=as_stored)


def _cached_parts(name: str, build: Callable, *args, as_list: bool = False, as_stored: bool = False) -> dict[str, list[bd.Shape]]:
    entry = cache_dir() / name
    own, files = _inputs(build, args)
    if enabled() and (entry / "manifest.json").exists():
        try:
            manifest = json.loads((entry / "manifest.json").read_text(encoding="utf-8"))
            # A newly resolvable module has no digest in the previous manifest.
            why = ("source set changed" if manifest["sources"].keys() != files
                   else _inputs_match(manifest, name, args, own))
            if why is None:
                t = time.monotonic()
                groups = _load(entry, manifest)
                print(f"      geometry cache hit: {name} ({sum(map(len, groups.values()))} solids, "
                      f"{len(manifest['sources'])} sources unchanged) in {time.monotonic() - t:.1f}s", flush=True)
                return groups
            print(f"      geometry cache miss: {name}: {why}", flush=True)
        except Exception as exc:  # a damaged entry is rebuilt, never trusted
            print(f"      geometry cache miss: {name}: unreadable entry ({exc})", flush=True)
    # Parts several engines or groups are made of (`core.shared_parts`) are kept on their own beside the entries, so
    # rebuilding this entry reuses those that did not change.
    with _sharing(cache_dir() / "shared") if enabled() else sharing(None), guarded():
        groups = build(*args)
    if as_list:
        groups = {"parts": list(groups)}
    for solids in groups.values():
        for solid in solids:
            if _kind(solid) is None or not solid.solids():
                raise TypeError(f"{name}: cache only {'/'.join(KINDS)} shapes holding solids, "
                                f"got {type(solid).__name__} {getattr(solid, 'label', None)!r}")
    if enabled():
        _store(entry, groups, name, args, own, files)
        if as_stored:
            return _load(entry, json.loads((entry / "manifest.json").read_text(encoding="utf-8")))
    return groups


KEEP = 3  # stored versions of one builder, besides those this process used
_used: set[Path] = set()


def bake_group(cache: Path, name: str, build: Callable, *args, data_files=()) -> list[bd.Shape]:
    """``build(*args)`` -> [solids] for a preview bake, stored under ``cache/groups-v1`` by what it is (`shared_part`):
    engines whose group comes from the same builder and arguments use one entry. ``name`` is for the log.

    Additional non-Python inputs must be repository-relative paths.
    """
    if not enabled() or os.environ.get("MEDIS_BREP_CACHE") == "0":
        return build(*args)
    start = time.monotonic()
    parts, how = shared_part(cache / "groups-v1", build, args, data_files)
    print(f"BREP {name} {how} {len(parts)} parts {time.monotonic() - start:.2f}s", flush=True)
    return parts


def shared_part(store: Path, build: Callable, args: tuple, data_files=()) -> tuple[list[bd.Shape], str]:
    """The solids of ``build(*args)`` and "hit" or "miss", from ``store/<builder>/<key>``.

    The key is what makes the part: the builder with everything it can reach (`_inputs`), the exact values of its
    arguments (`core.shared_parts.describe`, which refuses a value it cannot spell out) and the source of any function
    among them. No engine's name is in it unless it is an argument. `shared` calls inside ``build`` use the same store.
    """
    fn = inspect.unwrap(build)
    name = re.sub(r"[^\w.]+", "-", f"{fn.__module__}.{fn.__qualname__}")
    with _alone(store / name):
        parts, _, how = _shared_part(store, name, build, args, data_files, lambda built: (list(built), None))
    return parts, how


def _shared_part(store: Path, name: str, build: Callable, args: tuple, data_files, pack: Callable) -> tuple[list[bd.Shape], object, str]:
    """The stored solids, their layout and "hit" or "miss". ``pack`` turns what ``build`` returned into the two."""
    described = tuple(describe(a) for a in args)
    own, files = _inputs(build, args)
    for extra in functions_in(args):
        more_own, more_files = _inputs(extra, None)
        own, files = {**own, **more_own}, files | more_files
    files.update(data_files)
    sources = {rel: _sha(ROOT / rel) for rel in sorted(files)}
    key = json.dumps([_fixed_inputs(name, described), own, sources], sort_keys=True)
    folder = store / name
    entry = folder / hashlib.sha256(key.encode()).hexdigest()
    index = entry / "manifest.json"
    if index.is_file():
        try:
            manifest = json.loads(index.read_text(encoding="utf-8"))
            if manifest["sources"] == sources and _inputs_match(manifest, name, described, own) is None:
                parts = _load(entry, manifest)["parts"]
                os.utime(entry, None)
                _used.add(entry)
                return parts, manifest["layout"], "hit"
        except Exception as exc:
            print(f"BREP {name} invalid entry: {exc}", flush=True)
    with _sharing(store), guarded():
        built, layout = pack(build(*args))
    _store(entry, {"parts": built}, name, described, own, files, layout)
    _used.add(entry)
    # Use the stored copy, not the shapes just built: a shape read back from BREP tessellates differently from the
    # one in memory, so this makes a cold bake write the same GLB as a warm one, and lets two engines that build the
    # same part share it byte for byte in a family library (scripts/family_library.py, #330).
    parts = _load(entry, json.loads(index.read_text(encoding="utf-8")))["parts"]
    older = [p for p in folder.iterdir() if p not in _used and len(p.name) == 64
             and all(c in "0123456789abcdef" for c in p.name) and (p / "manifest.json").is_file()]
    for stale in sorted(older, key=lambda p: p.stat().st_mtime_ns, reverse=True)[KEEP:]:
        shutil.rmtree(stale)
    return parts, layout, "miss"


def stored_facts(build: Callable, *args):
    """What ``build(*args)`` says in plain JSON data, kept while nothing it can reach changes: for a check that builds
    parts only to count or name them."""
    if not enabled():
        return build(*args)
    fn = inspect.unwrap(build)
    name = re.sub(r"[^\w.]+", "-", f"{fn.__module__}.{fn.__qualname__}")
    described = tuple(describe(a) for a in args)
    own, files = _inputs(build, args)
    key = json.dumps([_fixed_inputs(name, described), own, {rel: _sha(ROOT / rel) for rel in sorted(files)}], sort_keys=True)
    target = cache_dir() / "facts" / f"{name}-{hashlib.sha256(json.dumps(described).encode()).hexdigest()[:12]}.json"
    with _alone(target):
        try:
            kept = json.loads(target.read_text(encoding="utf-8"))
            if kept["key"] == key:
                return kept["facts"]
        except (OSError, ValueError, KeyError):  # none yet, or damaged: ask the builder
            pass
        with _sharing(cache_dir() / "shared"), guarded():
            facts = json.loads(json.dumps(build(*args)))
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps({"key": key, "facts": facts}), encoding="utf-8")
        tmp.replace(target)
        return facts


class _NotStorable(Exception):
    """The store cannot give back ``result`` as it was built."""

    def __init__(self, result):
        super().__init__(type(result).__name__)
        self.result = result


def _pack(result) -> tuple[list[bd.Shape], object]:
    """The solids of a builder's result, and where each belongs in its lists, tuples and dicts (JSON)."""
    solids: list[bd.Shape] = []

    def visit(value):
        if isinstance(value, (list, tuple)) and type(value) in (list, tuple):
            return [type(value).__name__, [visit(v) for v in value]]
        if type(value) is dict and all(isinstance(k, str) for k in value):
            return ["dict", [[k, visit(v)] for k, v in value.items()]]
        if (type(value) not in KINDS.values() or value.children or getattr(value, "joints", None)
                or not value.solids() or any(value is s for s in solids)):
            raise _NotStorable(result)
        solids.append(value)
        return None

    return solids, visit(result)


def _unpack(layout, solids):
    if layout is None:
        return next(solids)
    kind, held = layout
    if kind == "dict":
        return {k: _unpack(v, solids) for k, v in held}
    return {"list": list, "tuple": tuple}[kind](_unpack(v, solids) for v in held)


def stored_call(build: Callable, args: tuple, kwargs: dict):
    """``build(*args, **kwargs)`` from the shared store, for a builder that returns a solid, or lists, tuples and dicts of
    them (`scripts.check_memo.run_memo`). What the store cannot give back as it was, a shape with children or joints or a
    face, is handed over as built. A builder or an argument that cannot be keyed is called as if there were no store."""
    fn = inspect.unwrap(build)
    signature = inspect.signature(fn)
    if not enabled() or any(p.kind not in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY) for p in signature.parameters.values()):
        return build(*args, **kwargs)
    bound = signature.bind(*args, **kwargs)
    bound.apply_defaults()
    names, values = tuple(bound.arguments), tuple(bound.arguments.values())
    try:
        tuple(map(describe, values))
        _inputs(fn, values)
    except (TypeError, OSError):
        return build(*args, **kwargs)
    call = functools.wraps(fn)(lambda *given: fn(**dict(zip(names, given))))
    store = cache_dir() / "shared"
    name = "call." + re.sub(r"[^\w.]+", "-", f"{fn.__module__}.{fn.__qualname__}")
    start = time.monotonic()
    try:
        with _alone(store / name):
            solids, layout, how = _shared_part(store, name, call, values, (), _pack)
    except _NotStorable as as_built:
        return as_built.result
    print(f"      stored call {how}: {fn.__qualname__} ({len(solids)} solids) in {time.monotonic() - start:.1f}s", flush=True)
    return _unpack(layout, iter(solids))


def _sharing(store: Path):
    """Take the `core.shared_parts.shared` calls of the block from ``store``."""
    def take(build: Callable, *values) -> list[bd.Shape]:
        start = time.monotonic()
        parts, how = shared_part(store, build, values)
        print(f"      shared part {how}: {getattr(inspect.unwrap(build), '__name__', build)} "
              f"({len(parts)} solids) in {time.monotonic() - start:.1f}s", flush=True)
        return parts
    return sharing(take)
