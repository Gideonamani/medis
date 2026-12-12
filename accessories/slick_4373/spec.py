"""Local dimensions for the standalone Slick 4373 educational reconstruction."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Slick4373Spec:
    """Millimetres. Housing proportions are reconstructed from unscaled photos.

    Internal envelopes, gear profiles, clearances and clocking are illustrative.
    See research/02_slick_4373_magneto.md for evidence and applicability.
    """

    mount_radius: float = 37
    mount_thickness: float = 5
    pilot_radius: float = 30
    pilot_depth: float = 3
    frame_width: float = 89
    frame_height: float = 75
    frame_offset: float = 8
    frame_corner: float = 17
    frame_end: float = 57
    wall: float = 3
    cover_depth: float = 21
    distributor_radius: float = 26
    distributor_offset: float = 25
    distributor_depth: float = 13
    shaft_radius: float = 5.5
    coupling_radius: float = 23
    coupling_depth: float = 18
    terminal_pitch: float = 17
    shell_explode: float = 0
    cover_explode: float = 58
    distributor_explode: float = 33
    coupling_explode: float = -35


SLICK_4373 = Slick4373Spec()
