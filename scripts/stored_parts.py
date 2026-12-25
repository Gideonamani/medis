"""The parts of an engine as the geometry store describes them, without opening a BREP file.

A gate that needs a box, a role, a motion or a volume reads it from the store's manifest. The solid is loaded, and
checked against the manifest, when something asks for its shape (`wrapped`).
"""

from __future__ import annotations

import hashlib
import json
from functools import cached_property
from pathlib import Path

import build123d as bd

from scripts import geometry_cache as store


class StoredPart:
    def __init__(self, entry: Path, record: dict):
        self._entry, self._record = entry, record
        self.label, self.volume, self.is_valid = record["label"], record["volume"], record["valid"]
        self.part_role, self.part_motion = record["role"], record["motion"]

    @cached_property
    def fingerprint(self) -> str:
        """Of the stored BREP: the geometry and where it stands. Two engines with the same part in the same place agree."""
        return hashlib.sha256((self._entry / self._record["file"]).read_bytes()).hexdigest()

    def bounding_box(self) -> bd.BoundBox:
        from OCP.Bnd import Bnd_Box

        x0, y0, z0, x1, y1, z1 = self._record["box"]
        box = Bnd_Box()
        box.Update(x0, y0, z0, x1, y1, z1)
        return bd.BoundBox(box)

    @cached_property
    def solid(self) -> bd.Shape:
        (part,), = store._load(self._entry, {"groups": {"one": [self._record]}}).values()
        return part

    @property
    def wrapped(self):
        return self.solid.wrapped


def stored_list(name: str, build, *args) -> list[StoredPart]:
    """`geometry_cache.cached_list`, with parts that are not loaded yet. A miss builds and stores the group first."""
    return _stored(name, build, args, as_list=True)["parts"]


def _stored(name: str, build, args: tuple, as_list: bool) -> dict[str, list[StoredPart]]:
    entry = store.cache_dir() / name
    manifest = _current(entry, name, build, args)
    if manifest is None:
        store.cached_parts(name, build, *args, as_list=as_list, as_stored=True)
        manifest = _current(entry, name, build, args)
        if manifest is None:
            raise RuntimeError(f"{name}: the geometry store did not keep what it built")
    return {group: [StoredPart(entry, record) for record in records] for group, records in manifest["groups"].items()}


def engine_parts(entry: str, build, *args) -> list:
    """The parts of one group for an engine check: stored ones not loaded, or built afresh with `CAD_GEOMETRY_CACHE=0`."""
    return stored_list(entry, build, *args) if store.enabled() else store.cached_list(entry, build, *args)


def engine_groups(entry: str, build, *args) -> dict[str, list]:
    """`engine_parts` for a builder that returns {group: parts}."""
    return _stored(entry, build, args, as_list=False) if store.enabled() else store.cached_parts(entry, build, *args)


def _current(entry: Path, name: str, build, args: tuple) -> dict | None:
    try:
        manifest = json.loads((entry / "manifest.json").read_text(encoding="utf-8"))
        own, files = store._inputs(build, args)
        same = manifest["sources"].keys() == files and store._inputs_match(manifest, name, args, own) is None
        return manifest if same else None
    except (OSError, ValueError, KeyError):
        return None
