# Oil flow clip checked against Lycoming 60294-7 Fig. 2-3

Issue #170 follow-up. C172P 17274010 / O-320-D2J, `oil-flow` clip (first released in PR #196).

- **Source.** Lycoming 60294-7-13 Direct Drive Overhaul Manual (register `lyc-60294-7`), Section 2, Fig. 2-3
  "Lubrication Diagram - 4 Cylinder Engines" (manual page 2-2, PDF page 11) and para. 2-14. Para. 5-7 says the
  pressure screen housing opening is plugged when an oil filter or thermostatic valve is fitted, so the spin-on
  filter stands in the pressure screen's place in the circuit. Fig. 2-5 (AIO-320/AIO-360 inverted system with
  separator and scavenge pump) does not apply to the O-320-D2J.
- **What changed.** The first clip ran pump, filter, then cooler. Fig. 2-3 runs pump, oil cooler by-pass valve and
  cooler, pressure screen, relief valve, then the right and left crankcase oil headers. The clip now follows that
  order and adds the branches it left out: camshaft and main bearings (three mains, `X_*_MAIN_CENTER` datums),
  crankpins (front main to pin 1, centre main to pins 2 and 3, rear main to pin 4), splash to the pistons and pins,
  idler gears and tachometer drive, the relief valve on the right half (`OIL_RELIEF_BOSS_XYZ`, `measured`) with its
  spill to the sump, and the gravity return down each 68987 pushrod shroud tube. The propeller governor branch is
  left out: the C172P has a fixed-pitch propeller.
- **Evidence.** Order and branches: `documented` (Fig. 2-3). Bearing and relief valve positions: engine datums.
  Every passage inside the castings remains `illustrative`; no drilled gallery is modelled.
- **Rule for the next clip.** Before drawing a system flow, find the manufacturer's schematic for that system
  and engine family, and cite it in the clip. A flow traced only from the modelled hardware shows where the parts
  are, not where the fluid goes.
