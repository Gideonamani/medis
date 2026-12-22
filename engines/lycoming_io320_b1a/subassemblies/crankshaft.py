"""Moved to `families.lycoming_parallel_valve.cranktrain.crankshaft` (issue #330, slice 2).

This name is the same module object, so old imports (private names included) keep working on open branches.
"""

import sys

from families.lycoming_parallel_valve.cranktrain import crankshaft as _moved

sys.modules[__name__] = _moved
