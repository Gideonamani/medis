"""Moved to `accessories.plane_power_10_1051.geometry`. This name stays so existing imports and commands keep working."""

import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("accessories.plane_power_10_1051.geometry", run_name="__main__")
else:
    sys.modules[__name__] = importlib.import_module("accessories.plane_power_10_1051.geometry")
