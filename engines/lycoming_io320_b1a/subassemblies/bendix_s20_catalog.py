"""Moved to `accessories.bendix_s20.catalog`. This name stays so existing imports keep working."""

import importlib
import sys

sys.modules[__name__] = importlib.import_module("accessories.bendix_s20.catalog")
