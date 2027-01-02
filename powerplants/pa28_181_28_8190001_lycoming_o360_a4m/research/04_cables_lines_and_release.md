# Archer II and Archer III: cables, fuel hoses and what release needs

2 January 2027. Finish level: L2, as for the Comanche 250. Both aircraft share one engine, mount and firewall, so what follows is drawn once for both unless it says otherwise.

## 1. Sources

| Source | Used for |
|---|---|
| Piper parts catalogue 761-678 (Archer II), Fig. 42 | Front baffles are low sloping ramps: 63244-02 (left), 99577-00 (right) |
| 761-678 Fig. 44 | Engine controls: throttle cable 455 350, mixture cable 455 352, both through one plate in the firewall (item 35); carburetor heat cable 554 095 by itself; rod ends 452 606; clamps and a swivel |
| 761-678 Fig. 45 | Fuel: hoses from the engine pump to the carburetor, and the pressure gauge's hose 63901-07. The electric pump's blast hose and the tees on it end at serial 28-7990626, so this aircraft has neither |
| Maintenance manual 761-679, Ch. 61-10-00 p. 2 | With the crankshaft at TC, propeller tips at two and eight o'clock |
| Photographs the owner filed on 2 January 2027 (Drive, Archer folder, "Archer Engine Bay Photo Index"): Archer III 9M-DRJ, views 02, 06, 07, 09 and 17; Archer II N6415C, left and right | Lower plug leads, clips and loops; what the foil-wrapped hoses are; brake fluid bottle |
| The owner's Archer III photographs, as read in [03](03_archer_iii_firewall_forward.md) section 8 | At least five hoses in orange sleeves between engine and firewall; lines clamped to the mount |

The catalogue figures show which parts exist and what they join. They give no sizes and no places, so **every route and every opening in the firewall is an estimate** (`illustrative` in `spec.py`).

## 2. What was added

`pa28_lines.py` draws six lines, each from a real connection on the engine to an opening in the firewall:

| Line | From | To |
|---|---|---|
| Throttle | Lever on the carburetor's shaft | Plate near the middle of the firewall |
| Mixture | Lever on the carburetor's mixture stem | The same plate |
| Carburetor heat | Lever on the air box valve's shaft, outboard of the float bowl | Its own seal |
| Tachometer | The accessory housing's drive | Its own seal |
| Fuel, pump to carburetor | Elbow on pump LW-15472's outlet | Tee on the carburetor's inlet |
| Fuel pressure | The other arm of that tee | Fitting in the firewall |

- The bare engine draws both carburetor levers pointing straight at the firewall, where a cable would pull along the lever and turn nothing. Here they hang down, square to their cables.
- `scripts/fit_pa28_lines.py` finds the corners. It reads both aircraft's finished GLBs and keeps 6 mm from everything in either, so one set of routes serves both.
- Shapes that any installation can use (hose ends, fittings, straps, rod ends) are in `powerplants/service_lines.py`. The Comanche still has its own copies.

## 3. What was corrected

- **Lower plug leads.** The bare engine clips them to the intake pipes, where cylinder 4's ran into its own exhaust stack in both aircraft. Photographs of both Archers show them along the bottom of the rocker covers, in a clip on each lowest screw, with a loop below each plug. `pa28_lower_leads.py` draws that; from the magnetos to the crossing clamp they are still the engine's.
- **Foil-wrapped hoses.** The list for the Archer III called them heater hoses. View 09 shows both on the fittings of an air-conditioning compressor, behind its clutch pulley. Our aircraft has no air conditioning, so nothing is missing and the heater hose 63633-208 stays as it was.
- **Brake fluid bottle.** Black on both Archers.
- **Propeller clock.** It stood at one and seven o'clock with the crankshaft at TC: 60 degrees had been measured from the port side, not from the top. It is 30 now, which is two and eight.
- **Archer II front baffles.** Upright sheets stood in both inlets. They are low trays now, as on the Archer III.
- **Exploded view.** The upper cowling lifts off by itself before the propeller comes off, as on the ramp.

## 4. Left for later (#589)

Section 8 of [03](03_archer_iii_firewall_forward.md) has the full list with its evidence. Not needed for a first release, in the order a student would notice them: the Archer III's carburetor heat duct (85479-003) and alternator cooling hose (63633-198), the Archers' own starter and alternator colours, primer lines, relays and ribbed cabin-air ducts on the firewall.
