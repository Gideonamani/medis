# Lycoming O-320-D2J and Cessna 172P installation study

## Reference aircraft and engine

The modeled factory configuration applies to Cessna 172P N5208K, serial 17274010, the first serial in the 1981-model range. The identity is documented by the FAA registry. The service manual supplements §11 with §11A for the D2J and identifies the conventional four-cylinder wet-sump engine. The factory serial configuration does not establish later modifications to the specimen. [FAA registry](https://registry.faa.gov/aircraftinquiry/Search/NNumberResult?NNumberTxt=5208K) · [Cessna D2065-3-13](https://intaerotechamt.com/Cessna/C172_7786_SM.pdf)

## IO-320-B1A to O-320-D2J change list

| Interface | IO-320 project configuration | O-320-D2J evidence and action |
| --- | --- | --- |
| Family geometry | 5.125 in bore, 3.875 in stroke, 8.5:1 for project B1A. Staggered four-cylinder layout. | §11A-8 confirms the same nominal bore, stroke, and ratio, and 160 hp at 2,700 rpm. Reuse the visible shell, cylinder stations, valve gear exterior and bowls of standard shapes as a study. Part interchangeability and internal D2J geometry remain unresolved. |
| Fuel metering | Rear-facing RSA servo. Metered fuel goes to the upper flow divider and individual cylinder nozzles. | §11A-40 and the 172P POH describe the updraft float carburetor on the lower sump flange. Lycoming IPC calls out 61B26214, 10-5217, and gasket 66224. Model the throat, mounting flanges, bowl, and controls. |
| Sump and inlet | 74513 study with aft servo pad and four induction sleeves. | PC-O-320-D2J Fig. 14 identifies LW-10828 and four 78914 pipe connections. Build a separate sump, bottom throat and four runners. Main visual landmarks are the split-line flange, four pipe axes and the carb pad. The lower belly, wall thickness and tube sweeps are illustrative. |
| Ignition and accessory drive | Current IO baseline includes dual Slick occurrence studies plus PA-30-specific generator, starter, governor and injection accessories. | §11A-8 gives Slick 4251/4250 baseline assignment and 1-3-2-4. Use neutral accessory envelopes and 172P belt-driven charging geometry. The shared visual shell does not establish interchangeability of accessory housings. |
| Air and exhaust | Side-serviced remote Piper airbox and four open-ended stack runs. | §11A refers to §§11-3, 11-45 and 11-70–73. The 172P POH §7 shows ram air from the lower front cowl, through a filter and airbox to the carb. Four risers feed an under-engine muffler with a cabin-heat shroud. A separate No. 3 riser shroud supplies carb heat. The removable muffler mounts at the riser joints shown in Fig. 11-5. The stock figure identifies support at the under-engine riser and muffler joints. |
| Firewall, mount, cowl | Piper twin tube mount from the respective nacelle firewall. | Cessna Fig. 11-1 and Fig. 11A-1 anchor the top/bottom cowl split and four isolators. Use prop axis, firewall plane, and mounts to orient the engine. Stock service checks use cowl removal and a lower-front air filter. The drawn wall and stud station coordinates are study geometry. |

Family-wide variation still matters. Older 172M examples with the O-320-E2D are visual references for form and duct separation only. A 172N H2AD side view does not define D2J accessory or muffler support coordinates. Use D2J Lycoming IPC and Cessna §11A for configuration and §11 for installations that §11A explicitly incorporates. [D2J IPC](https://www.lycoming.com/sites/default/files/attachments/O-320-D2J%2520Parts%2520Catalog%2520PC-O-320-D2J.pdf) · [172P POH §7 and §9](https://www.cpaviation.com/images/downloads/Cessna%20172P.pdf) · [Hartzell 172 exhaust map](https://hartzellaviation.com/products/aircraft-exhaust-system/cessna/172-lycoming) · [Related 172M cowling-off views](https://www.aircraft.com/aircraft/200735591/1974-cessna-172m-skyhawk)

## Study coordinates and verification

The engine keeps the existing study crank axis and the front case datum. Set the firewall at X = −790 mm in that engine frame. Carry the cowling, mount, muffler collector, lower-cowl induction airbox and service openings in `powerplants/layouts.py`. Cowl and firewall numeric dimensions, accessory envelopes, duct sizes and exhaust routing are illustrative. Use a physical serial-matched survey to replace them. Keep the Cessna riser clamps and slotted connections at the muffler in the next refinement, and measure any additional support fitted to the specimen before adding it.

## CAD result and service screen

The 172P study uses a lower-front filter and an airbox ahead of the updraft carburetor. The muffler support bands follow the four modeled riser slip joints. Their nominal center coordinates in engine mm are (−504, ±211, −254) for the forward pair and (−531, ±107, −254) for the aft pair. The heat shroud and takeoff follow the No. 3 riser. A Cessna-specific No. 3 lower ignition lead clears its carb-heat duct and leaves the standalone D2J harness configuration reusable.

The forward filter pull cleared the cowl with the retainer removed. The draft muffler drop sweep, tested after removing the lower cowl and released exhaust parts, had zero modeled neighbors in its swept bounds. Evaluate the actual nose gear, riser clamp release, muffler rotation and shroud clearances on the aircraft. A straight tool envelope at the No. 3 upper plug crosses the side baffle seal. It clears in the modeled seal-release state. Verify whether actual seal deflection or removal provides that access.

The static mesh screen found no remaining crossings for the cold-air and carb-heat ducts within its selected envelope. The family exterior includes reused case, heads, prop support and accessory envelopes, and the older study lugs still locate the draft four-point mount. Actual 172P thrust angle, isolator axes, accessory brackets and cowl contours remain survey inputs. The GLB is a full exterior visualization and the accompanying STEP contains the newly built solids.
