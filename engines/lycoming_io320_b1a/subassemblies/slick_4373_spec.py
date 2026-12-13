"""Moved to `accessories.slick_4373.spec`. This name stays so existing imports keep working."""

import importlib
import sys

sys.modules[__name__] = importlib.import_module("accessories.slick_4373.spec")
