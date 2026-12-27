# O-320-D2J casting and accessory release review

**Draft. Publication approval is pending.** This review covers the standalone Lycoming engine and the distinct Cessna 172P installation for serial 17274010. See the [source dossier](../engines/lycoming_o320_d2j/research/05_d2j_accessory_port.md).

## Standalone scope

- Both reconstructed LW-18402-2 crankcase halves, paired 21A21533-05 housing and corrected 73818 gasket. The rear Type 1 geometry and gasket trace describe the recovered study. Confirm the as-built dowel and gasket relief stack separately.
- The 56C23075 tube, 72059 base gasket, 74065 seal and LW-14798 gage. Include the forward starboard case boss and blended guide in the same model.
- ALX-8403 shoe brackets, pivot fasteners, adjusting link and belt. Keep the final part labels connected to the standalone assembly audit and description.
- The stock LW-10828 sump, PR #18 drainbacks and the downstream ignition and wiring work.

The standalone static review GLB reopened with 572 meshes and all 572 native solids passed validity. The web release still requires the operating, exploded and reassembly roles and a clear teardown path for the revised filler and mounting stack.

## Installed scope and hold points

- The C172P mount datums now follow the redesigned Type 1 bore axes, which sat 9.7 mm (upper) and 3.2 mm (lower) off the truss axes before; `scripts/check_d2j_casting_rebuild.py` fails if they drift apart. Confirm the 0551023-1 truss and stock J-9613-49 isolator fit under [#7](https://github.com/Gideonamani/medis/issues/7).
- The study's 58°/58° filler axis put the seated tube 35.1 mm³ into 8406R mount bolt 2. The axis is now tilted 4.3° about the same seat, to 62° elevation and 55° aft yaw, which clears that bolt by 2.0 mm and keeps the service cap allowance 1.8 mm from the open oil door. Seated and withdrawal checks are clean, and the fully withdrawn tip passes the outer door by 25.4 mm. That tilt ran the tube into the 0551023-1 mount's upper starboard leg, so [#155](https://github.com/Gideonamani/medis/issues/155) turned it again, to 66° and 47° (dossier 05). The direction is a reconstruction: confirm the as-built boss axis on a specimen.
- The installed S2495-8 hoses now run from the rebuilt housing lands to the upper 8406R elbow and the early 172P lower MS20825-8 tee, on the refitted study routes (`INSTALLED_REFIT`). Confirm the elbow drillings and flare clocking, and resolve support anchors, sleeve size, coupling tool access and service movement under [#8](https://github.com/Gideonamani/medis/issues/8). After the static freeze, use the same exported run for both oil states.
- The hot sequence follows the lower housing connection through the supply hose to the upper cooler inlet, then from the lower outlet through the return hose to the upper housing connection. The cold sequence bypasses the cooler. Put **schematic** on pump passages, thermostatic valve drilling and motion, internal fittings and cooler core, and filter-to-engine galleries without traced bore geometry.
- Recheck the installed disassembly and reassembly paths under [#11](https://github.com/Gideonamani/medis/issues/11). The standalone and installed path results apply to their own GLBs.

The final descriptor, source SHA and published links belong in the MEDIS release record after the complete approval ladder. [Draft PR](https://github.com/Gideonamani/medis/pull/38) · [Drive review gallery](https://drive.google.com/drive/folders/1sAkk9eFxaVVB0-MYXMY6EINkWZdcD2zv)
