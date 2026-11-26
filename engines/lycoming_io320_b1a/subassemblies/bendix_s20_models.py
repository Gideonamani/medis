"""text-to-cad entry points for the Bendix S-20 component assembly."""

from cad import model

from engines.lycoming_io320_b1a.subassemblies.bendix_s20 import build_bendix_s20


@model
def bendix_s20_assembled():
    return build_bendix_s20()


@model
def bendix_s20_figure_24():
    return build_bendix_s20(catalog_pose=True)


if __name__ == "__main__":
    bendix_s20_assembled()
    bendix_s20_figure_24()
