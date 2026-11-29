# IO-320-B1A crankshaft and camshaft

The reference configuration is the wide-deck, standard 0.27 in propeller flange shown in Lycoming PC-303. The models represent the assemblies for interactive education. Dimensions inferred for CAD are tagged in `spec.py`; the engine coordinate system and axial stations live in `interfaces.py`.

## Research findings

| Source and locator | Used for this model |
| --- | --- |
| [Lycoming PC-303](https://www.lycoming.com/sites/default/files/attachments/IO-AIO-LIO-AEIO-320%2520Parts%2520Catalog%2520PC-303.pdf), Fig. 5, p. 1-6 (PDF 16) | B1A assembly 75012 and bare crankshaft 75008, front expansion plug STD-1211, internal plug 61510, gear dowel STD-1065, original 61155 gear, 61156 lockplate, STD-847 screw and 76098 camshaft. The center flange view keys the six bushings to the No. 1 throw. |
| [Lycoming SI 1098Q](https://www.lycoming.com/service-instruction-no-1098q), Fig. 2, Tables 1–2 | The standard flange has a 4.75 in bolt circle, 0.27 in thickness and 7/16 in propeller bolt size. Sequence from the front, clockwise from the No. 1 throw is 72065, 72064, 72063, 72063, 72064, 72063. The nominal indexed diameter is 0.67275 in and the others 0.62575 in. The short bushing is 0.48 in tall and the other two are 0.90 in. The 0.38 in flange is a separate configuration. |
| [Lycoming SSP-1776-5](https://www.lycoming.com/special-service-publication-no-1776-5), Direct Drive Chart G, Ref. 500, 501, 502, 510, 514–516 | Shaft journal range 2.3745–2.3760 in, rod journal range 2.1235–2.1250 in. Production rod side clearance 0.004–0.010 in. Stock camshaft clearance is specified, without a manufacturing drawing of the journal or lobe in these tables. |
| [Lycoming PC-303](https://www.lycoming.com/sites/default/files/attachments/IO-AIO-LIO-AEIO-320%2520Parts%2520Catalog%2520PC-303.pdf), Fig. 7, p. 1-8 (PDF 18) | B1A lists the 74996 plain and 75072 fuel-pump idlers, two 77309 bushings and two LW-13796 supports. Cam rear stack is tachometer shaft 76121, cross pin 78368, centering spacer 76118 and MS16625-1081 retaining ring. The figure shows the timing wheel as part of the cam assembly. |
| [Lycoming 60294-7 Direct Drive Overhaul Manual](https://www.kitplanes.com/wp-content/uploads/2020/07/Lycoming-Overhaul-Manual-60294-7.pdf), Fig. 2-7, §§1-8, 7-72, 7-99–100 | The crank turns clockwise when viewed from the rear. One idler connects crank to cam, so those shafts turn in the same direction at 2:1 crank-to-cam speed. The other idler is driven by the crank. The timing marks identify a single crank tooth, a gap and a tooth on the timing idler, and two adjacent cam teeth. |
| [Lycoming SB 475C supplement 1](https://www.lycoming.com/sites/default/files/attachments/SB475C-S1%2520Crankshaft%2520Gear%2520Replacement%2520as%2520an%2520Alternative%2520to%2520SB-475C_0.pdf), Table 2 | 13S19646 and associated hardware are a later configuration. The model preserves the PC-303 historical stack and does not assert what is installed on any particular engine. |

## Hardware images

- The [Univair 61155 gear photograph](https://www.univair.com/lycoming/61155-lycoming-crankshaft-gear/) and Fig. 7 show the dish-like flange, short teeth, off-axis dowel and slotted rear drive. These guide the geometry of the historical crank gear.
- The [Aircraft Spruce 74996 reference](https://www.aircraftspruce.com/catalog/eppages/lycominggears_07-13374.php) and [supplementary 74996 photo](https://www.ebay.com/p/734194496) show the solid web, raised hub, and plain bore, without a drilled lightening pattern.
- The [Lycoming family crankshaft photograph](https://www.aeroexpo.online/es/prod/lycoming-engines/product-171397-82671.html) shows the stepped nose, machined bearing lands, forged contours and journal oil holes. The published image does not identify the shaft by part number.
- The [76097 full camshaft](https://www.ebay.com/itm/186425819624) and [rear-detail photograph](https://www.ebay.com/itm/276676225518) show the family lobe pattern and integral rear gear shape. These are explicit family comparisons. The [76098 cataloged sales reference](https://airparts.aero/shop/lycoming-camshaft-76098-1914) was located but its image could not be retrieved. [Lycoming SSP-499C](https://www.kitplanes.com/wp-content/uploads/2020/07/LYCOMING-NUMERICAL-PARTS-HISTORY-SSP499C.pdf) records LW-11754 as a later part for 76098. No replacement configuration is inferred from the 76097 photos.

## CAD decisions

- Keep the 75012 bearing and throw datums shared with the current engine core. The crank has four throws, three bearing stations, a more narrowly contoured set of forged webs and individually labeled front and rear hardware. Web contours, plug details, hidden oil passages and uncataloged axial locations remain reconstructions. The steel finishes indicate machined and forged surfaces. Exact alloy and treatment remain unresolved.
- Build the 76098 as a standalone assembly with six representative lobes, three bearing lands, an integral solid-web gear and separate tach-drive hardware. Two opposing cylinders share each intake lobe in the model. Lobe peaks are centered on educational exhaust and intake stroke midpoints. True lobe profiles, lift, follower geometry and valve event angles require exact-part measurements or a profile drawing.
- Reconstruct the timing gears and support coordinates using Fig. 2-7 proportions, the inherited cam center height and a visually estimated gear count. Tooth profiles and backlash are illustrative. Timing dots show the documented alignment pattern at the reference pose. They are separate from the operational cam-lobe timing assumptions.
- The accessory housing, magneto drives, fuel pump plunger, vacuum pump and propeller governor drives are outside the shaft exports. The timing train shows both idler positions so the path toward these accessories can be modeled next.


## Dimensional evidence

| Interface | Inches | Millimetres | Evidence | Locator |
| --- | ---: | ---: | --- | --- |
| Stroke | 3.875 | 98.425 | Documented | 60297-31, Section 2 |
| Crank throw | 1.9375 | 49.2125 | Derived | Stroke divided by two |
| Main journal modeled diameter | 2.3750 | 60.325 | Documented range, selected value | SSP-1776-5, Ref. 500, Chart G |
| Rod journal modeled diameter | 2.1250 | 53.975 | Documented range, selected value | SSP-1776-5, Ref. 501, Chart G |
| Standard propeller flange thickness | 0.27 | 6.858 | Documented | SI 1098Q, Table 1 |
| Propeller bolt circle | 4.75 | 120.65 | Documented | SI 1098Q, Fig. 2 |
| Crank gear stepped dowel | 5/16 to 1/4 by 9/16 | 7.9375 to 6.35 by 14.2875 | Documented | PC-303, Fig. 5 item 3 |
| Cam journal modeled diameter | 1.125 | 28.575 | Reconstructed | Engine core baseline, Ref. 514 provides its clearance range |
| Cam-to-crank center height | 4.173 | 106.0 | Reconstructed | Engine packaging and 60294-7 Fig. 2-7 layout |
| Cam lobe nose lift | 0.295 | 7.5 | Illustrative | Educational cam profile |
| Actual valve events and ground profile |  |  | Unresolved | Requires exact-part dimensional evidence |

The crank pins and bearing lands use the case stations in `interfaces.py`. The crank gear locates in a rear pilot recess with a separate dowel and screw. The camshaft uses three case lands and individual lobe sweep pockets. Each shared intake has two tappets at a common axial station. Both idler supports locate in separate rear case sockets.

## Crankshaft section and forging revision

The supplied section matches 60294-7 Fig. 7-17, p. 7-13. It shows four tapered cheek transitions, two more between opposite throws, a hollow nose with a deep plug seat, paired oil-slinger lips, hollow crankpins and diagonal drillings. The manual identifies the forging as chrome-nickel-molybdenum steel and the journals as nitrided (§2-9). The drawing is used for shape and oil-passage topology. Each CAD passage diameter, diagonal drill angle and web profile remains reconstructed. The figure's A and B dimensions are sludge-tube installation depths for the listed older engines. They do not specify cheek geometry.

The default IO-320-B1A model follows the constant-speed configuration in the figure with the internal plug and open nose. The fixed-pitch plug arrangement and the earlier sludge tubes are explicit educational options. PC-303 Fig. 5 does not list sludge tubes for the B1A and 60294-7 §§2-9 and 7-61 limit their applicability to crankshafts originally equipped with them. The sectioned comparison shows the older tube arrangement so it can be compared with the supplied drawing.

### Registered section comparison

The first overlay aligned the main centerline and the propeller flange front face and used the 3.875 in stroke to apply a single scale to both image axes. It exposed an axial error of about 11 mm at the first crankpin, around 7 mm at the center main, a short forward register, and a bore step too far aft of the flange. The revised axial stations are reconstructed from Fig. 7-17. The figure covers a family of engines and its projection includes scan distortion, so the overlay gives approximate proportions. It does not certify IO-320-B1A dimensions.

The integrated nose collar, center oil cavity, rear oil pocket and visible bushing contours are educational reconstructions. The production clearance values and shaft diameters in the service limits remain the source for their documented interfaces.

| Station from crankcase nose datum | Fig. 7-17 image estimate | First draft | Revised CAD |
| --- | ---: | ---: | ---: |
| No. 1 pin center | −143 mm | −132 mm | −143 mm |
| No. 2 pin center | −195 mm | −186 mm | −196 mm |
| No. 3 pin center | −302 mm | −298 mm | −303 mm |
| No. 4 pin center | −357 mm | −352 mm | −356 mm |
| Center main midpoint | −249 mm | −242 mm | −248.5 mm |

The shaft and case use these reconstructed stations together. The camshaft's tappet stations were rebuilt from the revised cylinder positions, with a shorter rear cam bearing land to clear the No. 4 exhaust lobe.

## Verification

- Native CAD and reopened GLB were reviewed from isometric, plan and accessory-end views. The six STEP and GLB exports cover the crankshaft, camshaft and combined timing train. The timing-index pose contains 23 separately labeled valid solids.
- Journal sizes, propeller-flange bushing sizes and indexing, and pairwise interference at the reference pose passed. The gear outlines were checked for overlap in one-degree steps across 720 degrees of crank rotation. Case, bearings, shaft, connecting rods and idlers were checked at 0, 90, 180 and 270 degrees.
- The relative kinematic check confirms a clockwise crank and cam when viewed from the rear, with the cam turning half as far. The modeled intake and exhaust lobe peaks line up with all eight tappet stations at the illustrative event centers.
- The overlay keeps the documented journal sizes, and its rear outline includes the modeled drive gear and fasteners beyond the bare shaft in the figure. Residual differences in cheek contours and oilway angles remain visible in the overlay. The GLB and STEP deliverables use the B1A constant-speed configuration, while the comparison section shows the legacy tubes.
- Drive contains the source photos, the before-and-after overlay, the revised section and the model inspection sheets. The engine Drive manifest records the exported files and hashes.

### Cheek profile correction

The annotated comparison identifies two distinct features in the throw profile. The sides of the journal window and the lower outer walls are straight in the longitudinal section. The slope is confined to the outer shoulders near the journal crown. The CAD starts with a constant-section web and cuts two local shoulder bevels. The bevel depth and axial run are reconstructed from Fig. 7-17 and the annotated drawing. The crankpin stations, journal diameters and oil passages are carried through from the registered section.
