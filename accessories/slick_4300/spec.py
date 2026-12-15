"""Champion L-1363J §11.2 sheet 2. Exterior dimensions reconstructed in mm."""
from accessories.slick_4373.spec import SLICK_4373 as CASE

# M3859 frame and M3902 housing, item 5 differs.
COUPLINGS = {"4371": "M3163", "4373": "M3529"}
BLOCK_X = CASE.distributor_offset
SOCKET_Z = CASE.frame_end + CASE.cover_depth + 5
EXIT_Z = SOCKET_Z + 12
HALF_PITCH_Y = HALF_PITCH_VERTICAL = CASE.terminal_pitch / 2
BORE_D = 7.2
SOCKETS = tuple((BLOCK_X + x, y) for x in (-HALF_PITCH_Y, HALF_PITCH_Y)
                for y in (-HALF_PITCH_VERTICAL, HALF_PITCH_VERTICAL))
