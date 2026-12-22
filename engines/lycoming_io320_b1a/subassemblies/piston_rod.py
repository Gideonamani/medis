"""Moved to `families.lycoming_parallel_valve.cranktrain.piston_rod` (issue #330, slice 2).

This name is the same module object, so old imports (private names included) keep working on open branches.
"""

import sys

from families.lycoming_parallel_valve.cranktrain import piston_rod as _moved

sys.modules[__name__] = _moved
