"""Moved to `families.lycoming_parallel_valve.valvetrain.timing_gears` (issue #330, slice 6).

This name is the same module object, so old imports (private names included) keep working on open branches.
"""

import sys

from families.lycoming_parallel_valve.valvetrain import timing_gears as _moved

sys.modules[__name__] = _moved
