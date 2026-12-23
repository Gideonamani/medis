"""Moved to `families.lycoming_parallel_valve.starter_ring_gear` (issue #330, slice 6).

Imported, this name is the same module object, so old imports keep working on open branches. Run as a script, it
exports the assembled, bare and exploded views as before.
"""

import sys
from copy import copy

from families.lycoming_parallel_valve import starter_ring_gear as _moved

if __name__ == "__main__":
    import build123d as bd

    from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import export_views

    assembled = _moved.build_ring()
    bare_labels = ("74414_dark_cast_support_and_pulley", "turned_hub_face")
    bare = bd.Compound(children=[copy(part) for part in assembled.children if part.label in bare_labels])
    export_views("starter_ring_gear", {"assembled": assembled, "bare": bare, "exploded": _moved.build_ring(True)})
else:
    sys.modules[__name__] = _moved
