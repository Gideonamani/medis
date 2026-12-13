"""text-to-cad entry point for the Electro MZ-6222 starter. The geometry lives in `accessories.electro_mz_6222`."""

from cad import model

from accessories.electro_mz_6222.geometry import *  # noqa: F401,F403  (keeps `mz_6222.build_starter` and friends)
from accessories.electro_mz_6222.geometry import build_starter


@model
def mz_6222_starter():
    return build_starter()


if __name__ == "__main__":
    mz_6222_starter()
