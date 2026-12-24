"""Let engines that are made of the same part build it once.

A builder marks a piece of its work as a part in its own right with ``shared(build, *values)``: ``build`` is a named
function returning a list of solids, and ``values`` are the plain values that make the part what it is, never the name
of the engine it is for. Two engines that arrive at the same function and the same values are asking for the same part.

Nothing is remembered here: called on its own, ``shared`` just calls ``build``. While `scripts/geometry_cache.py` is
building a cached group it takes these calls over and reuses the stored part.

Standard library only.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import fields, is_dataclass
from enum import Enum

_store: Callable | None = None


def shared(build: Callable, *values) -> list:
    """The solids of ``build(*values)``: a new list of new objects, which the caller may move and relabel."""
    return list(build(*values) if _store is None else _store(build, *values))


def describe(value) -> str:
    """The exact text of a plain value, for a cache key: numbers, strings, enums, and tuples, lists, dicts, dataclasses,
    `Datums` and module functions of them. Anything else is refused, because its text could leave out what makes it
    different. A function is only named here: whoever keys on it must add its source (`functions_in`)."""
    if value is None or type(value) in (bool, int, float, str):
        return repr(value)
    if isinstance(value, Enum):
        return f"{type(value).__name__}.{value.name}"
    if isinstance(value, Datums):
        return f"Datums{describe(value.declared())}"
    if isinstance(value, (tuple, list)):
        return f"{type(value).__name__}({', '.join(map(describe, value))})"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{describe(k)}: {describe(v)}" for k, v in value.items()) + "}"
    if is_dataclass(value) and not isinstance(value, type):
        return f"{type(value).__name__}({', '.join(f'{f.name}={describe(getattr(value, f.name))}' for f in fields(value))})"
    if _is_module_function(value):
        fn = inspect.unwrap(value)
        return f"{fn.__module__}.{fn.__qualname__}"
    raise TypeError(f"{type(value).__name__} is not a plain value, so a part cannot be shared by it")


def functions_in(value) -> Iterator[Callable]:
    """Every function inside a value that `describe` accepts."""
    if isinstance(value, Datums):
        yield from functions_in(value.declared())
    elif isinstance(value, dict):
        yield from functions_in((*value, *value.values()))
    elif isinstance(value, (tuple, list)):
        for v in value:
            yield from functions_in(v)
    elif is_dataclass(value) and not isinstance(value, type):
        yield from functions_in(tuple(getattr(value, f.name) for f in fields(value)))
    elif _is_module_function(value):
        yield value


def _is_module_function(value) -> bool:
    fn = inspect.unwrap(value) if callable(value) else None
    return inspect.isfunction(fn) and "<" not in fn.__qualname__ and fn.__closure__ is None


class Datums:
    """Only the named values of an engine's interfaces or spec, read once: what a shared part may depend on.

    Reading a name that was not declared is a `LookupError`, so a builder cannot use a value its cache key leaves out.
    A declared name the engine does not have stays an `AttributeError`, as on the engine's own module. `calls` gives,
    for a function of the engine, the arguments it may be called with; the results are read once like the rest."""

    def __init__(self, source, names: Iterable[str], calls: dict[str, Iterable[tuple]] | None = None) -> None:
        names, calls = tuple(names), calls or {}
        self._names = {*names, *calls}
        self._values = {n: getattr(source, n) for n in sorted(names) if hasattr(source, n)}
        self._results = {n: {args: getattr(source, n)(*args) for args in calls[n]}
                         for n in sorted(calls) if hasattr(source, n)}

    def declared(self) -> tuple[dict, dict]:
        return self._values, self._results

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        if name in self._values:
            return self._values[name]
        if name in self._results:
            return lambda *args: self._results[name][args]
        if name in self._names:
            raise AttributeError(name)
        raise LookupError(f"{name!r} is not declared for this shared part: add it to the names its cache key covers")


@contextmanager
def sharing(store: Callable | None):
    """Send every `shared` call in the block to ``store(build, *values)``; None sends them straight to ``build``."""
    global _store
    before, _store = _store, store
    try:
        yield
    finally:
        _store = before
