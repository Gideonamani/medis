# O-540-A4E5 carburetor

Step 5 of the build order ([#643](https://github.com/Gideonamani/medis/issues/643)), 2026-12-29. The carburetor is the Marvel-Schebler MA-4-5, setting 10-4404-1, Lycoming `61C26134`; what it
is made of and where its sizes come from is in [its own record](../../../accessories/marvel_schebler_ma45/research/01_ma45.md). Code: `families/lycoming_parallel_valve/o540/carburetor_mount.py`.

## How it is fitted

| What | Value | From |
| --- | --- | --- |
| Place | Under the front half of the sump, X -421.8, on the centre line | `measured`: [dossier 05](05_oil_sump.md) |
| Gasket `66224` | 3.020 in square; 1.2 mm thick | `documented` outline (MA-4-5 dossier); `illustrative` thickness |
| Fasteners | Four studs `31C-15` of the sump, washers `STD-35`, lock washers `STD-475`, nuts `STD-1410` | `documented`: PC-515-A4E5 Fig. 19 |
| Way round | Bowl aft, throttle lever to starboard, fuel inlet to port | `reconstructed`: Superior SVIOM01 Fig. 1-2, an O-360 with the same pad; Fig. 19 agrees that inlet and lever are on opposite sides |

## Checks

`scripts/check_o540_a4e5_sump.py` now has the carburetor in it: flange on gasket, gasket on pad, studs in their holes, the two bores in line, and no overlap with the sump, its lower mounts or
the case. Result, 2026-12-29: no faults among 229 parts and 624 neighbouring pairs. The bores step 0.3 mm. The lowest point of the engine is now the carburetor's drain boss, at Z -465.

Picture, in Drive: `1-RniNT7Lsf8Yx67nUXd5bAnPVpKJDE20`, sha256 `64402e80112b09706a8b9d6649df63689645de28151bedea0a5e0457b0b6262a`.

## Open

- A photograph of an O-540-A4E5 from below or from the side would confirm which way the bowl faces.
- The airbox below it, the fuel line and the two control cables belong to the aircraft.
