"""Build any registered engine, whichever family it is of (`core/engine_registry.py`)."""

from __future__ import annotations

from importlib import import_module

from core.engine_registry import engine
from families.lycoming_parallel_valve.variants import VARIANTS


def standalone_groups(engine_id: str, **kwargs) -> list[tuple[str, object, tuple]]:
    """(name, group function, its arguments) of the bare engine, in assembly order."""
    if engine_id in VARIANTS:  # its modules load through the family, which CI and the geometry store follow
        return VARIANTS[engine_id].standalone_groups(**kwargs)
    return import_module(engine(engine_id).assembly_module).standalone_groups(**kwargs)
