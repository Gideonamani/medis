"""Give ``@memo`` builders in a check script the reuse they get in a ``cad`` model build.

``cad``'s ``@memo`` memoises a call only inside a model build; called from a plain script, as every check is, it runs
the builder again on each call. The IO-320 plumbing check, for one, built the 74513 sump five times over (30 s).
Inside ``run_memo()`` a call outside any ``cad`` build is memoised for the rest of the run, the way a model build
does it (``cad.engine.model.BuildContext.memo``):

* the first call runs the builder and keeps a separate placement of its result (``cad.engine.model.instance``: new
  objects sharing its geometry), so what the first caller changes on its copy never reaches a later call;
* each later call with equal arguments gets a new placement of that kept result;
* arguments are keyed by value only when they are plain (numbers, strings, booleans, None, and tuples of them);
  any other call, and any result that is not geometry, runs the builder as before;
* with the geometry store on (``scripts/geometry_cache.py``), the first call of a run takes the result from there when
  nothing the builder can reach has changed since it was stored (``stored_call``);
* inside a real ``cad`` build nothing changes: ``cad`` memoises as it always does.

The hook wraps ``cad.engine.model.Memo.__call__``; ``scripts/test_check_memo.py`` pins that behaviour against the
locked ``cad``. ``CAD_RUN_MEMO=0`` turns it off.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from dataclasses import dataclass, field

import build123d as bd


@dataclass
class MemoStats:
    hits: int = 0
    misses: int = 0
    passed_through: int = 0
    names: dict[str, int] = field(default_factory=dict)


def _plain(value) -> bool:
    if isinstance(value, (int, float, str, bool, type(None))):
        return True
    return isinstance(value, tuple) and all(_plain(v) for v in value)


def _key(marked, args: tuple, kwargs: dict):
    if not all(_plain(a) for a in args) or not all(_plain(v) for v in kwargs.values()):
        return None
    typed = lambda v: (type(v).__name__, repr(v))  # 1, 1.0 and True stay distinct
    return (str(marked.script), marked.name, tuple(map(typed, args)), tuple(sorted((k, typed(v)) for k, v in kwargs.items())))


def _geometric(value) -> bool:
    if isinstance(value, bd.Shape):
        return True
    if isinstance(value, (list, tuple)):
        return bool(value) and all(_geometric(v) for v in value)
    if isinstance(value, dict):
        return bool(value) and all(_geometric(v) for v in value.values())
    return False


@contextmanager
def run_memo():
    """Memoise @memo builders for the duration of the block (see the module docstring); yields its MemoStats."""
    from cad.engine import model as CM

    from scripts.geometry_cache import stored_call

    stats = MemoStats()
    if os.environ.get("CAD_RUN_MEMO", "1") == "0":
        yield stats
        return

    def placement(value):
        if isinstance(value, (list, tuple)):
            return type(value)(placement(v) for v in value)
        if isinstance(value, dict):
            return {k: placement(v) for k, v in value.items()}
        return CM.instance(value)

    original = CM.Memo.__call__
    kept: dict = {}

    def call(self, *args, **kwargs):
        if getattr(CM._CONTEXT, "build", None) is not None:
            return original(self, *args, **kwargs)
        key = _key(self, args, kwargs)
        if key is None:
            stats.passed_through += 1
            return self.function(*args, **kwargs)
        if key in kept:
            stats.hits += 1
            stats.names[self.name] = stats.names.get(self.name, 0) + 1
            return placement(kept[key])
        result = stored_call(self.function, args, kwargs)
        if _geometric(result):
            stats.misses += 1
            kept[key] = placement(result)
        else:
            stats.passed_through += 1
        return result

    CM.Memo.__call__ = call
    try:
        yield stats
    finally:
        CM.Memo.__call__ = original
