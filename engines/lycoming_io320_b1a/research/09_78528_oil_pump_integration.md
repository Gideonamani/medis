# IO-320-B1A 78528 oil pump body integration

## Evidence and scope

PC-303 Fig. 10 identifies the 78528 body, 60746 driving impeller, 78532 driven impeller, and 61174 drive shaft. Overhaul manual 60294-7 Fig. 5-6 and §§5-17 and 5-28 describe the housing mounting and engagement of the pump shaft lobes in the crank gear. The 78528 face and opposite views constrain the body outline, three ears, gear pocket, bearing collars and transverse bridge. The archived component study records the digitized outline and the 480 px image frame. [PC-303](https://www.lycoming.com/content/parts-catalog-io-aio-lio-aeio-320) · [Identified pump photos](https://safeskiesparts.com/products/lycoming-oil-pump-housing-78528-0520-21) · [Component study source](https://github.com/Gideonamani/lycoming-io320-ttc/blob/3f72460ac0fa45a2f21c3e3b02492e23ad06a428/engines/lycoming_io320_b1a/subassemblies/accessory_housing_oil_pump.py)

| Interface or feature | Adopted geometry and evidence |
| --- | --- |
| Open mounting face | Sits at the inside rear accessory housing wall. The open pocket faces the housing. Local +X points toward the crank. Placement follows the current 76112 housing and manual topology. |
| In-plane profile | Transfer the component study’s traced rim, three ears and two bore centers. The 0.235 mm/px scale is a reconstruction. The circular bore on the driving side registers to the shared crank axis. The driven bore sits approximately 29.4 mm lower in the retained study scale. |
| Axial sections | Map the component study's rear bridge and collar proportions into the existing illustrative 13 mm mounting-face-to-main-shoulder envelope. This sets a draft axial packing constraint. |
| Drive bore and fastening | Clear the current 16.9 mm modeled 61174 shaft with the existing illustrative 17.4 mm bore. The reconstructed 8.2 mm ear holes follow the photo and approximate the PC-303 5/16 hardware. The shaft and indexed tang derive from the existing crank gear interface. |
| Oil route | Retain the current sump-to-housing pickup. Check that its modeled outlet lands inside the pump pocket. Flow, sealing, impeller teeth, working clearances and the pressure outlet require dedicated evidence and modeling. |
| Open details | Hidden drilling, impeller axial stack and plug detail need metrology. Lycoming SB 555A identifies the body’s pipe plug. The current build focuses on the installed body and direct coupling. |

Keep one installed 76112 housing on the engine datums. Reuse the photo-derived component body from its own build function so later work can refine its local geometry separately. Check the casting and shaft at the indexed crank pose, the rotating gear envelopes, the three mounting axes and the pickup outlet before promoting the draft. Archive the reopened STEP and GLB with the earlier component studies. [Aft casting dossier](07_oil_sump_accessory_housing.md) · [SB 555A](https://www.lycoming.com/content/service-bulletin-no-555a)

## Installed Rev 02 review

The first trial found two small contact regions at the ends of the housing webs and a restricted pickup mouth. The indexed build clears the traced profile by extending the local web relief. A 5 mm deep modeled entry opens the existing pickup into the pocket. These are CAD fit dimensions.

The delivered STEP reopened as 18 valid solids. It cleared the 32 existing bolt axes and 211 pair checks at a 0.05 mm³ reporting threshold, including the indexed crank slot and rotating gear envelopes. All three pump bolt probes and the 12 mm pickup-mouth probe cleared. The reopened GLB shows the body, bridge, drive shaft, and retaining hardware in the installed housing. The 74513 reservoir capacity and hydraulic checks remain open. [Earlier component study archive](https://drive.google.com/file/d/15Wj7089U0EVX6_l6TSLRxiVzgtjGc7R8/view) · [Rev 02 archive folder](https://drive.google.com/drive/folders/1cL78sqBtzUb06lb9vXDA2eLBqGpwXUqj)
