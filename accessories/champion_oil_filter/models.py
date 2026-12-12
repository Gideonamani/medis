"""text-to-cad entry points for the Champion CH48000-series spin-on oil filters."""

from cad import model

from accessories.champion_oil_filter.geometry import build_filter


@model
def champion_ch48111_1():
    """O-320-D2J (Cessna 172P): 5.73 in can."""
    return build_filter("CH48111-1")


@model
def champion_ch48111_1_cutaway():
    return build_filter("CH48111-1", cutaway=True)


@model
def champion_ch48110_1():
    """IO-320 (PA-30 / PA-39): 4.48 in can."""
    return build_filter("CH48110-1")


if __name__ == "__main__":
    champion_ch48111_1()
    champion_ch48111_1_cutaway()
    champion_ch48110_1()
