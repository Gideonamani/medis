"""Moved to `accessories.charging_units.geometry`. This name stays so existing imports and commands keep working."""

import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("accessories.charging_units.geometry", run_name="__main__")
else:
    sys.modules[__name__] = importlib.import_module("accessories.charging_units.geometry")
