# Bendix S4LN-21 · reading the operating cycle

This guide supplements the standalone LW-51360-37 study for [#103](https://github.com/Gideonamani/medis/issues/103).
Open **Bendix S-20 magneto** in Explore and follow the two shafts.

1. Start at the drive end (−Z). The impulse bushing (53), rotating magnet (8),
   small gear (10) and breaker cam (14) turn together in the running model.
   The coil (3) stays fixed as the magnet changes the flux through its core.
2. At the breaker end (+Z), the cam times the interruption of the primary
   current. The rapid field change induces a high voltage in the secondary.
   The distributor selects the plug lead. The clip shows the mechanical drive
   only. Contact opening, voltage, sparks and impulse spring release are outside it.
3. Pause halfway through. The magnet has made one turn and looks as it did
   at the start. The distributor gear (24) has made half a turn in the opposite
   direction. Both return to their starting orientations at the end.

In **Exploded**, watch the distributor housing lift clear before moving sideways.
Reassembly reverses that path. These are teaching sequences, not service instructions.

## Evidence and limits

| Evidence | Scope |
| --- | --- |
| DOC · [PC-303 usage B, Fig. 24, pp. 4-3–4-6](catalog.py) | Item identities and part numbers. Plate coordinates are for labels only. |
| ILL · [standalone geometry](geometry.py) | The model uses 24 and 48 teeth and a 27 mm shaft offset. These are model values, pending dimensional confirmation. |
| ILL · [motion definition](../../scripts/explore_accessories/bendix_s20.py) | Two drive turns per distributor turn. Absolute direction and speed are illustrative. |

## Verification

Run `python -S scripts/test_bendix_operating.py` from the repository root.
Checking just the endpoints would also admit a stationary gear. The
[test](../../scripts/test_bendix_operating.py) checks intermediate orientations
and transforms a point on the distributor axle at every sample. It must stay
27 mm from the drive axis in the same location, even though the gear rotates.
This checks generated tracks before export. Mesh clearance, installed timing
and reopened GLB playback require separate checks.
