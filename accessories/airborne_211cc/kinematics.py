"""Local Z-up section. Positive CCW angles are viewed from the drive end."""
import math

from .spec import dim


def vane_radius(angle: float) -> float:
    """Positive ray/ellipse intersection, inset for the flat tip and running gap."""
    x, y = math.cos(angle), -math.sin(angle)
    a, b, e = dim("major"), dim("minor"), dim("offset")
    q = (x/a)**2 + (y/b)**2
    h = x*e/a**2
    return (h + math.sqrt(h*h + q*(1 - (e/a)**2))) / q - dim("clearance")
