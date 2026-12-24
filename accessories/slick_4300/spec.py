"""Champion L-1363J §11.2 sheet 2. Exterior dimensions reconstructed in mm."""
from accessories.slick_4373.spec import SLICK_4373 as CASE

# M3902 housing on all three; frame M3859 on the 4371 and 4373, M3900 on the 4370 (L-1363J p. 11-4). Item 5 differs.
# The 4370 is the plain-drive (no impulse coupling) model on the same 4300-series housing (PC-203-6 Fig. 24 item 7).
# The 4200-series 4250 (plain) and 4251 (impulse, M3163) are their own models, accessories/slick_4250; they are listed
# here because the engines look up every Slick they place by its coupling.
COUPLINGS = {"4370": None, "4371": "M3163", "4373": "M3529", "4250": None, "4251": "M3163"}
BLOCK_X = CASE.distributor_offset
SOCKET_Z = CASE.frame_end + CASE.cover_depth + 5
EXIT_Z = SOCKET_Z + 12
HALF_PITCH_Y = HALF_PITCH_VERTICAL = CASE.terminal_pitch / 2
BORE_D = 7.2
SOCKETS = tuple((BLOCK_X + x, y) for x in (-HALF_PITCH_Y, HALF_PITCH_Y)
                for y in (-HALF_PITCH_VERTICAL, HALF_PITCH_VERTICAL))
