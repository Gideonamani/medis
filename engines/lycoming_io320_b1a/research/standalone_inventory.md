# IO-320-B1A standalone source inventory

[Issue #165](https://github.com/Gideonamani/medis/issues/165) · Milestone 1 · MEDIS 4222a78 · 19 December 2026

This audit compares source files with the eleven groups in the [D2J standalone assembly](../../lycoming_o320_d2j/assemblies/standalone_engine.py). It records candidates for integration. It establishes neither installed fit nor catalogue applicability. The D2J names below are comparison keys. The B1A needs fuel injection in place of the D2J carburetor.

## Assembly boundaries

Names in the second column are relative to [subassemblies](../subassemblies/) unless prefixed with [assemblies/](../assemblies/). A module can serve multiple groups. A row can include dependencies and placement examples as well as builders.

| D2J group | IO-320-B1A sources | Integration decision |
| --- | --- | --- |
| crankcase | crankcase, assemblies/phase1_core | Start with both halves and account for hardware once. The open core is a cutaway fixture. |
| crankshaft | crankshaft, assemblies/phase1_core | Forward the common crank angle. Check flange bushings against the ring installation. |
| valvetrain | camshaft, hydraulic_tappet, gear_train, timing_gears | build_valvetrain includes the idlers. Adding a second timing assembly would duplicate them. |
| pistons_and_cylinders | piston_rod, cylinder_assembly, assemblies/phase1_core | Use the per-cylinder rod pose and add the cylinder assemblies. Check the shared rocker and pushrod interfaces at each pose. |
| spark_plugs | assemblies/pa30_accessories | Inspect _spark_plugs placements and reconcile eight plug IDs with the harness endpoints. |
| starter_ring | starter_ring_gear, assemblies/pa30_accessories | Use _ring_on_crank as the placement reference. Check the pinion against this ring before choosing a motor. |
| accessory_housing | oil_sump_accessory, accessory_housing_oil_pump, oil_pump_78528 | Select one housing and reconcile pump contents before combining the casting studies. |
| sump_and_carburetor | oil_sump_accessory, rsa_5ad1, fuel_distribution, assemblies/pa30_accessories | Pair the sump with the RSA servo and divider. Trace inlet and outlet interfaces to the individual nozzles. |
| accessories | assemblies/pa30_accessories, assemblies/installation_datums, governor_vacuum_pump, oil_filter_bypass, lw_15473, slick_4373, slick_4373_spec | Audit accessory_groups one entry at a time. Exclude plugs, ring, servo and divider when assembled separately. Verify the governor, pump and ignition configuration before adopting PA-30 placements. |
| induction_and_drains | assemblies/pa30_routes, assemblies/io320_system_plumbing | Separate engine-side routes from installation runs. Inventory each drain termination before claiming complete coverage. |
| harness | assemblies/pa30_routes, assemblies/installation_datums | Check ignition_endpoints for both plugs on each cylinder. Establish engine-only supports independent of the airframe. |
| alternatives | bendix_s20, bendix_s20_catalog, charging_variants, plane_power_10_1051, plane_power_10_1051_photo, mz_6222 | Component geometry and alternative equipment require configuration evidence. Do not install multiple magneto or charging options together. |
| installation | dynafocal_mount, pa30_airbox, pa30_exhaust_baffles, pa30_strainers | Keep airframe fit separate. Review the RSA inlet cartridge and harness clamps individually before excluding the entire modules. |
| reference | bendix_s20_models, slick_4373_models, timing_train, cylinder_figure21, assemblies/engine_mount_fit, assemblies/phase1_core_sweep, assemblies/visual_gallery | Use for component review, sweep or fit comparisons. Do not append these complete scenes to the engine. |

## Design reflection

The [starter entry point](../subassemblies/mz_6222.py) imports a component builder, while [the installed accessory study](../assemblies/pa30_accessories.py) constructs its own preview motor in _starter. Counting the entry point as an installed motor would hide a gap. Verify the selected starter against the applicable catalogue, pad and pinion before replacing the envelope.

Run `python -m unittest scripts.test_io320_inventory` to check source coverage without building CAD. Package initializers are excluded. The test does not measure solids, overlaps or motion. Those checks need the assembled model.
