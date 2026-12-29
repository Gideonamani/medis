# O-540-A4E5 ignition harnesses, spark plugs and intake pipes

Step 5 of the build order ([#655](https://github.com/Gideonamani/medis/issues/655)), 2026-12-29: harnesses `67U20638` (right, Slick M-2962) and `67U20639` (left, M-2961) with
the clips, plates and ties of bag `01P19762-4-17`; twelve `REM38E` plugs; and the six `70485` intake pipes, which the lower leads run outside of and which the build list had missed.

Code: `harness_routes.py` (where each lead runs, plain numbers), `subassemblies/ignition.py`, `accessories/slick_m2961` (the cap), `subassemblies/induction.py` and
`families/lycoming_parallel_valve/intake_pipes.py`. Check: `scripts/check_o540_a4e5_ignition.py`.

## Which lead goes where

LM-O-540, 74-30 p. 129 (PDF p. 152), Fig. 2 "Ignition Wiring Diagram" answers what the harness dossier left open.

| Magneto | Upper plugs | Lower plugs |
| --- | --- | --- |
| Left, `67U20639` | 2, 4, 6 | 1, 3, 5 |
| Right, `67U20638` | 1, 3, 5 | 2, 4, 6 |

Seen from behind, both caps run anticlockwise in the firing order, 1-4-5-2-3-6, 60 degrees apart. That is `documented`, and it is the way the magneto's own finger turns.
How far the ring is turned is `reconstructed`: the diagram draws number 1 at 120 degrees from straight right, and the 6351's outlets, as we have them, stand at 30, 90, 150 and so on.
Number 1 is put at 150, for both caps. 90 fits the diagram as well.

## Parts (PC-515-A4E5 Fig. 21, PDF pp. 56-57)

The bag's count fits the engine exactly, which is the best evidence for the layout. Only the numbers and names are `documented`; the places are `reconstructed`.

| Part | Number | In the bag | Where it is here |
| --- | --- | --- | --- |
| Three-wire clamp | `LW-16266-25-44` | 5 | Upper leads at cylinders 5 and 6; lower leads on a sump stud each side; lower leads at pipe 5 |
| Two-wire clip | `LW-14060` | 4 | Upper at 3 and 4; lower at pipes 3 and 6 |
| One-wire clip | `LW-16266-25-25` | 4 | Upper at 1 and 2; lower at pipes 1 and 4 |
| Six-wire clamp | `LW-16266-10-75` | 1 | The six lower leads where they cross, on a stud of the governor pad's cover |
| Rocker box screw | `STD-1874` | 6 | Under the six upper clips, at each cover's upper rear hole, in place of an `STD-1925` |
| Spark plug cable plate | `LW-M-2376` | 2 | Behind the case, the upper leads three in a row |
| Bracket | `72815` | 4 | Two to a plate, under housing bolts |
| No. 10 screw, washer, locknut | `STD-692`, `STD-425`, `STD-670` | 4 each | Plate to bracket |
| Zip strap | `76734` | 12 | Three to each group of leads |

Not placed: `STD-1916` (2), `STD-1925` (4), `STD-8`, `STD-160` and `STD-696` washers of the bag. The clips on pipe flanges, the sump and the housing go under the
engine's own fasteners. The harness dossier's bag, from the IO-540-T4B5, has two six-wire clamps; this engine's has one.

The fit to the bag is not proof. The figure says the parts are "to be added by customer per engine line drawing in the bag", and we do not have that drawing.

## The route

| What | Value | Evidence |
| --- | --- | --- |
| Lead | 5.0 mm | `documented` as the maker's 5 mm class (L-1318H 0.3); true outside size not published |
| Largest bundle through 0.44 in | 3 x 5 mm = 10.8 mm | `derived`; agrees with the three-wire clamp's number |
| Six leads in two rows of three | 19.3 mm | `derived`; the six-wire clamp's number says 0.75 in, 19.05 |
| Least bend | 20 mm, bundles 38 to 55, behind the caps 34 | `illustrative`: the maker gives none |
| Upper leads: over the magneto, along the top edge of the rocker covers | | `reconstructed`; the O-320-D2J's go the same way |
| Lower leads: crossing low behind the housing, then forward outside the intake pipes | | `reconstructed` from an owner's photograph of an injected 540, private: the lower leads hug the outside of the pipes, a cream three-wire plate stands behind cylinder 5 |
| Cap: low round cover, six ferrules, three `M-1553` screws | | Shape from Fig. 21; its height and the ferrules' size `illustrative` |
| Lead lengths | 0.6 to 1.3 m, as the route gives them | Not published. Not to be used to cut a lead |

In the photograph the upper leads may lie closer to the case than here. It does not show the front.

## Intake pipes (Fig. 12, PDF p. 38)

| Part | Number | On the engine |
| --- | --- | --- |
| Pipe | `70485` | 6 |
| Hose, 1-3/4 in I.D. x 2-3/16 O.D. x 1-3/4 long | `69603` | 6 |
| Hose clamp | `LW-15592-8-28` | 12 |
| Flange, loose on the pipe behind its rolled lip | `73346` | 6 |
| Bolt, washer, lock washer | `LW-25-1.25`, `STD-8`, `STD-160` | 12 each |
| Gasket | `71973` | 6, built with the cylinder |

The hose's sizes are `documented` by its name; the pipe's bore follows from them. The bend is `reconstructed` between the sump's connections and the heads' ports as one large radius, as
Fig. 12 and the photograph have it. All six pipes are one number, so they should be one shape. Ours differ a little from cylinder to cylinder, because the sump's connections were read
off figures ([dossier 05](05_oil_sump.md)): an open point there, not here.

**The head's intake port is wider here than on the published fours.** The family's flange bolts stand 23.5 mm from the port's middle, so they ran through a 1-3/4 in pipe; the O-320-H2AD
had met the same fault. The O-540 asks for `cylinder_assembly.WIDE_INTAKE`: bolts at 31 mm (`reconstructed`), the mouth and gasket opened to fit gasket `71973` (1-13/16 in inside), and
a boss behind the pad for the 1-1/4 in bolt. The O-320-D2J, IO-320-B1A and O-360-A4M keep the narrow port until they are drawn again.

## Checked

`scripts/check_o540_a4e5_ignition.py`, assembled, against the case halves, cylinders, housing, sump, gears, starter, front parts and alternator:

- 204 parts, each one sound solid; the counts of both tables above
- 2,935 pairs whose boxes meet: none more than the check's limit in one another
- leads at least 5.14 mm apart between middles (they are 5.0 across), at least 6 mm clear of the engine away from their ends
- no bend under 20 mm; each lead starts at an outlet of its magneto and ends on its plug

Not checked: the cowling and engine mount (none for this engine yet), a path to take each part off, and how the leads move.

## Open

- Number 1's outlet, 90 or 150 degrees: a photograph of a 6351 with its cap off, or of the cap's marks.
- Lead lengths, and every clip's true place: the line drawing in bag `01P19762-4-17`, or photographs of an O-540 from behind and both sides.
- The cap's height and ferrules: a cap beside a ruler.
- `70485`'s true shape: one pipe, square on, beside a ruler.
- The drain tubes and primer lines, not built yet, share the space under the cylinders with the lower leads.

## Pictures

Drive folder `1sLsOcUuW0YF_KxK8Q9E-JCQ9qNJFINhz`:

- `magneto-caps-close-up.png`, `1NI9y_Jtx98Mfh4-YmxpNSRpUBinkFXA5`, SHA-256 `1085aa07e29f46c236dc520d384f33a8dd9c1f2b54fdd82cf39c45436bb7e479`
- `whole-engine.png`, `1lXX1ohVzhJ-6q0FCDawznR3TmGHcwm-P`, SHA-256 `5d2d256dbdcfc8843d24589da66750356e6e819f347840e25c675c59ccb4dd35`
