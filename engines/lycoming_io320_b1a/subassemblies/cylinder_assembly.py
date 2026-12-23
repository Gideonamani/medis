"""Moved to `families.lycoming_parallel_valve.cylinder_assembly` (issue #330, slice 6).

This name is the same module object, so old imports (private names included) keep working on open branches.
"""

import sys

from families.lycoming_parallel_valve import cylinder_assembly as _moved

sys.modules[__name__] = _moved
