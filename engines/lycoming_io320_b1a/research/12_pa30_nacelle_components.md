# PA-30 induction, exhaust, baffling and fuel strainer studies

The working configuration is a normally aspirated PA-30 with an IO-320-B1A. The 1966 S/N 30-1231 airbox specimen gives an early-configuration reference. The project still needs an aircraft serial and side selection for final installation. This pass builds independent component CAD in local mounting frames and checks the exhaust spacing against the project cylinder stations.

## Geometry and placement evidence

| Item | Reference, datums and visible observations | Limit |
| --- | --- | --- |
| Induction airbox | Piper 753-645 §§8-23–27, 2E14, gives a paper element, lift-out access from the nacelle side and three cover studs. Fig. 8-5, 2E15 items 9, 12 and 14, places the box behind the engine with two duct sections. The view locates the box relative to the rear baffle, firewall mount and injector air path. Early assemblies 23883-000 and cover 23886-000 have a tagged salvage specimen. The 23883-005 photo provides a related view of a black circular housing, collar and tabs. | Verify early box profile, collar offset and clocking from dimensioned face and opposite views. The alternate-air door is on the plenum by the injector per §8-27. Its envelope belongs with the downstream duct. |
| Air element | Piper §8-25 and the round P617053/460-630 replacement listings establish the annular pleated paper appearance. The cover side, center bore and bottom seat provide the comparison datums. | Exact element dimensions and seal compression require the installed part. Pleat shape is represented geometrically. |
| Cooling baffles | Piper Fig. 8-5 items 1, 2, 5, 11, 20 and 22 identifies separate front, rear and side sheets. Relative datums are the rocker-cover pair, head fin tops and front ring gear. Airforms PA-30 kit photographs show formed sections and flexible cowl seals. The CAD covers the two side panels of a representative bank. | Side panels are shaped packaging studies. The complete front and rear closure, actual screw stations, cowl seal heights and oil-cooler aperture need cowl and baffle drawings. |
| Exhaust | Piper Fig. 8-5 items 21, 24–26 and Acorn 23850 parts diagram identify separate down-and-aft stacks with supports. The Acorn early left-bank parts are 23850-010 front and 23850-012 rear. Two-bolt exhaust pads on the existing cylinder CAD anchor both stacks. The cylinder centers and hanger direction anchor the underside routing. | Pipe bends and tail clock are provisional. Firewall hanger position, slip joint, outlet and thermal clearances require installed evidence. Piper shows cooling baffles around the heads and two exhaust stacks below them. The user image's shrouded generic exhaust provides a clearance cue for a separate hardware configuration. |
| Fuel selector strainer | Piper 753-645 Figs. 9-10 and 9-11, 2J20 and 2J22, locate the two units below the cabin floor. The bowl flange, central stem, screen disc, spring and retainer locate the geometry. Airborne 1H7-7 / Piper 492-136 used photographs give the squat fastened bowl, side ports and bracket. | Model the left selector as a packaging reference, with a central stack and service removal axis. Exact port clocking, internal valve and drain mechanism require measurement. |
| RSA inlet strainer | Precision Airmotive gives RSA-5AD1 2524145-12 / Lycoming 74534 for IO-320-B1A. Manual 15-338 Fig. 8 shows multiple inlet strainer/fitting configurations. The service axis, screening cylinder and seat are visible topology. | Configuration of the removable element must be verified on the 2524145-12 body. The current CAD shows a removable cartridge and seal, with the mating section reserved for the servo study. |
| Harness clamp | The user image shows short, supported wire and pipe runs around the heads and accessory area. Piper Fig. 8-5 calls out the spark-plug leads, injector lines and exhaust hangers. Use the front/rear baffle edges, magneto outlet and plug elbows to establish candidate support corridors. | Standalone cushioned clamp concept for a two-lead bundle. Stud, bracket, heat separation and support spacing remain unresolved. |

### Draft dimensions

| Parameter | Study value | Status and basis |
| --- | ---: | --- |
| Airbox shell outside diameter, depth | 164 × 84 mm | Illustrative packaging for the circular replacement and Piper service envelope. |
| Airbox cover studs | 3 | Documented in Piper 753-645 §§8-24 and 8-26. |
| Annular air element OD, ID, height | 140 × 95 × 54 mm | Illustrative, with upper and lower seats and a pleated ring. |
| Dirty-air and filtered-air collar OD | 72 / 84 mm | Illustrative local duct faces. |
| Selector bowl flange OD and depth | 78 × 22 mm | Reconstructed proportion from Fig. 9-10 and the 1H7-7 photo, illustrative absolute dimensions. |
| Servo screen OD and length | 12 × 28 mm | Illustrative within the RSA cartridge topology. |
| Exhaust stack OD and wall | 35 × 1.5 mm | Illustrative. The two-bolt gasket position and axis are derived from the existing cylinder solids. |
| Baffle sheet and seal height | 1.2 / 18 mm | Illustrative. The front and rear panel lengths follow the shared cylinder pitch. |
| Cushioned clamp clear bore | 12 mm | Illustrative for the present two-lead packaging. |

### Local interfaces and review frame

The airbox has a cover withdrawal axis and distinct cowl-inlet and plenum-outlet faces. The separate selector uses its bowl flange and centerline as local datums. The servo cartridge follows its insertion axis. Side baffles reference the pair of cylinder stations and seal outward toward the cowl. Their individual thickness and trim remain editable. Exhaust stacks use actual cylinder transformations and modeled exhaust gaskets. Their STEP preserves these engine-world flange datums for the next fit review.

The supplied rendering helps trace routing order and separation. Retain a short run around the rear accessories and along the upper baffle edges for the ignition harness, with a dedicated branch to each plug. Keep liquid lines clear of the exhaust envelope and reserve tool access at the plugs and fittings. Represent the airbox-to-injector duct, the inlet strainer pull direction and the underfloor selector as different interfaces. The exhaust support loads enter the firewall bracket, per Fig. 8-5.

### Sources

- [Piper 753-645 service manual mirror](https://aeroelectric.com/Reference_Docs/Piper/pa-30_pa-39_smv1998.pdf)
- [Piper 753-646 parts catalog](https://pipercomanche.info/piper/753_646-twin_comanche_parts_catalog-rev_198209.pdf)
- [Piper SL 411 and box identifier](https://pipercomanche.info/piper/service_letters/SL_0411.pdf)
- [1966 S/N 30-1231 airbox](https://aircraftpartsandsalvage.com/product/piper-pa-30-twin-comanche-air-filter-box-23883-00/)
- [Early airbox with its cover](https://baspartsales.com/products/23883-000-23886-000-piper-pa-30-airbox-assembly-with-cover-rh-or-lh) · [Related later assembly](https://baspartsales.com/23883-005-piper-pa30-air-filter-box-assembly/)
- [Round element application](https://www.aircraftspruce.ca/catalog/eppages/p617053.php) · [PA-30 FAA PMA cross-reference index](https://openairdocs.org/model/piper-pa-30/pma)
- [PA-30 stack map](https://www.acornwelding.com/pdf/Piper/Piper%20Twins/PA30-39.pdf) · [Airforms kit and materials](https://www.mcfarlaneaviation.com/products/PA30-PCOR/)
- [Piper fuel-selector catalog excerpt](https://data.ntsb.gov/Docket/Document/docBLOB?FileExtension=pdf&FileName=Miscellaneous_Excerpts+from+the+Piper%27s+Parts+Catalog-Master.pdf&ID=279494) · [Airborne 1H7-7 photos](https://baspartsales.com/492-136-airborne-1h7-7-fuel-selector-valve-assembly-lh/)
- [Precision Airmotive application listing](https://precisionairmotive.com/rsa-servos/rsa-5/) · [RSA operation and service manual](https://precisionairmotive.com/wp-content/uploads/2019/06/15-338e.pdf)

## Verification and handoff

The six standalone STEP files reopened as 41 named, valid solids. OpenCASCADE ran 55 exact intersection checks after a bounding-box filter and found no overlap above 0.08 mm³ within the subassemblies. The exhaust flanges use the modeled cylinder 2 and 4 exhaust axes, 47 mm stud pitch and 181.153 mm separation. The installed mesh prefit kept the two expected gasket contacts. The first front-stack sweep crossed one induction runner and two lower leads. Lowering and moving the sweep outboard cleared those three crossings on the 239-mesh Rev 02 exterior. Thermal separation, the real cowl opening, engine travel and exhaust hanger motion still require installation checks.

Renders use the reopened exported geometry. The housing and baffle profiles are visual approximations derived from the listed views. The model has no calibrated outline fit against a dimensioned 23883-000 specimen. The export uses millimetres in STEP. The airbox and strainers are local bench models. Only the exhaust stack pair is delivered in the engine frame so the two pad mates can be inspected directly.

For the next fit, choose the aircraft serial and nacelle side, then capture the firewall, cowl and service-panel references in one coordinate frame. Locate both duct ends and the alternate-air plenum, set the lower cowl clearance and hanger station, and measure the baffle brackets and harness clips on that airframe. Use those geometry inputs to bring the ignition routes into their supported corridors and reserve the fuel and oil routes around the exhaust. The selector bowl belongs in the fuselage model. The separately modeled inlet cartridge can be checked against a measured RSA servo bore.

### MEDIS reflection

- Trace each system to the airframe boundary before classifying a visually similar assembly. This prevents adding a second nacelle fuel bowl when the stock selector strainer is in the fuselage.
- Put servicing axes and flexible duct faces on the independent component model. This lets the airframe and engine routes agree on a connector while keeping each part editable.
- Screen new hot-side geometry against the last routing revision before packaging clamps. The proof here was the front exhaust sweep and its interference with the lower leads and runner. Keep temperature, vibration and maintenance clearance checks in the next installation pass.
