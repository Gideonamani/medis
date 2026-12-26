# The vacuum pump, its two lines and the tachometer cable on the C172P

The installed model left the vacuum pump pad open: the pump and the tachometer cable were modelled for #93, but never
added to `installation_parts()`. This note covers what was fitted, what each part rests on, and what is estimated.
Code: `c172p_engine_accessories.py`, sizes in `spec.py` (`C172P_VACUUM`).

## Sources

- **Cessna 172 parts catalogue, 1975 to 1976** (`cessna-172-ipc-1975-76`), Fig. 91 "Vacuum System", printed pp. 210-212.
  It lists the same C431003-0101 pump as the 172P (POH item A61-S), so its lines are used here. It is a similar
  model's catalogue: the 172P's own, P696-12, was not available for its vacuum figure.
- **N65107 photographs** (`cessna-172p-firewall-mount-battery-photos` and the rear detail in Research_Photos): both pump
  ports up, a tight U of bent tube on the aft port, and the hose leaving to port and running aft to the firewall.
- **PC-O-320-D2J Fig. 18** (`lyc-pc-o-320-d2j`), items 7-17: the pump drive already on the engine model.
- **Hardware listings** for the AN924-10D nut (military-fasteners.com) and the AN960-1416L washer (McMaster-Carr).

## What each line is

| Fig. 91 item | Part | In the model |
| --- | --- | --- |
| 37 | C431003-0101 pump | the 211CC's exterior on the engine's own 61098 drive, in place of its 60430 cover |
| 40 | 1K1-6-10 fitting | elbow in the forward (inlet) port, pointing to port |
| 35 | S1495-10-19.00 hose, relief valve to pump | 5/8 in hose, 482.7 mm along its centreline (19.00 in is 482.6) |
| 36 | S1494-16 clamp, 2 off | a spring clamp at each end |
| 32, 33, 34 | C482001-0401 relief valve, AN924-10D nut, AN960PD1416L washer | the threaded neck through the firewall, its nut and its forward washer |
| 39, 38 | 1K66-1 exhaust tube, 1250319-1 locator | bent tube from the aft (outlet) port, over the pump and down, open at its end |

The outlet is a short metal tube and not a hose: Fig. 91 lists no hose on that side.

## Evidence

- `documented`: part numbers, the hose's length, the nut and the washer.
- `derived`: the hose's 5/8 in bore from its dash number, and the 7/8 in thread from the dash 10 nut.
- `reconstructed` from the figure and the photographs: the shapes and sizes of the elbow, tube, locator, clamps and
  valve neck. The tube's run aft is 68 mm; the figure draws about 95 mm at the pump's scale, which would put its open
  end into the modelled firewall, and N65107 shows a tighter U.
- `reconstructed`: where the valve goes through the firewall (Y 200, Z 20 mm). Fig. 91's aeroplane view puts it well to
  port of the pump and lower. The place chosen is the clear bay between the upper left stiffener and the contactor
  cables, which the catalogue's hose reaches in one easy bend.
- `derived`: the hose's route, chosen for the catalogue's length, the largest bend radius and the most room round it.

Fig. 91 also settles two things the pump study left open: the inlet is the forward port and the outlet the aft one, and
both ports point up on this installation.

## Corrections made on the way

- **The tachometer cable's nut (#516).** It was a solid cylinder that ran 156 mm³ into the STD-2231 ring over the shaft's
  oil seal. A union nut is hollow: it is now counterbored over the ring and bears on the rim of the boss.
- **The pump's neck.** The 25C-22 studs of PC-O-320-D2J stand 20.3 mm proud of the pump's face and ran into its barrel.
  The neck is now 14 mm instead of 9, and the barrel 5 mm shorter, so the end cover and the ports stay where they were.
- **Washer 71596** in the pump drive had a 12 mm bore, too small for the pump's 15 mm splined coupling. It is now 15.6 mm.

## Checked

`scripts/check_c172p_engine_accessories.py` tests every part above against the installed powerplant: no overlap, 3 mm
of room except at listed fits, the seats on the ports, the contacts, the hose's length and bend, and the cable inside
its grommet. It now runs in CI.

## Not checked

- The 172P's own vacuum figure (P696-12), and where its valve sits on the firewall.
- Every size marked `reconstructed`, against a real part.
- Hose and tube movement as the engine rocks on its mounts.
- The regulator's body, its filter, the gauge and the instrument lines are in the cabin, outside this model.
