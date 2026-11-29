"""text-to-cad entry points for the Slick 4373 component assembly."""

from cad import model

from engines.lycoming_io320_b1a.subassemblies.slick_4373 import build_slick_4373


@model
def slick_4373_assembled():
    return build_slick_4373("assembled")


@model
def slick_4373_cutaway():
    return build_slick_4373("cutaway")


@model
def slick_4373_exploded():
    return build_slick_4373("exploded")


if __name__ == "__main__":
    slick_4373_assembled()
    slick_4373_cutaway()
    slick_4373_exploded()
