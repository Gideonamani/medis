# O-320-E2D parts-list hardware and 3D parts catalogue

## Scope and applicability

- The small hardware of the O-320-E2D and its 26 catalogue figures, read from the engine's own catalogue, Lycoming PC-203-6 (October 2011), E2D column. The same catalogue covers the O-320-E3D; rows used only on that engine are left out.
- List: [`hardware_list.py`](../hardware_list.py). Figures: [`ipc/figures/`](../ipc/figures/). Fitting code, shared with the O-320-D2J: [`ipc_hardware.py`](../../lycoming_o320_d2j/subassemblies/ipc_hardware.py).
- No row was copied from the D2J. Each was read on the list page and on its drawing, then compared with the D2J's PC-O-320-D2J (October 21, 2016).

## Sources and reference views

| Publication | Applicable models | Locator | Archive |
| --- | --- | --- | --- |
| Lycoming PC-203-6, October 2011 | O-320-E2D, -E3D | Figs. 1 to 26. Figure *n*: drawing on printed page 2*n* - 2, list on the next page | `lyc-pc-203-6` in [the register](../../../references/register.json) |
| Lycoming PC-O-320-D2J, October 21, 2016 | O-320-D2J | Figs. 1 to 22 | `lyc-pc-o-320-d2j` |

## What differs from the O-320-D2J

Part numbers and quantities are `documented`; sizes are the catalogue's own. Shapes are `illustrative` and positions are `reconstructed` on the modelled castings unless noted.

| PC-203-6 | O-320-E2D | O-320-D2J |
| --- | --- | --- |
| Fig. 1 | One 07A21443 bracket on the forward pad, a 73383 lockplate, an STD-1727 washer under the link's slot bolt | The bracket and an LW-13365 brace on the aft pad, a 76908 strut |
| Fig. 2 | 16 studs 38-13, 6 plugs 1102 (one on top of the right half), 4 plugs STD-1339 | 19 studs, 5 plugs, 5 plugs |
| Fig. 3 | 8 bearing halves 18D26098 | 4 of them and 2 of 18A26093 |
| Fig. 6 | Two AN6-34A bolts at the front main; one bolt on the nose; 19 plain and 12 lock washers | One bolt and one stud; two nose bolts; 20 and 13 |
| Fig. 15 | Magneto studs 2 of 31C-12 and 2 of 31C-19 | 4 of 31C-19 |
| Fig. 17 | LW-15472 fuel pump | 03D23350 cover |
| Fig. 19 | 69675 connector and STD-784 plugs at the oil cooler ports | 62417 bypass plug and two MS20823-8 elbows |
| Fig. 24 | One 61665 gear on an LW-12706 adapter (left, Slick 4371), one 68C19622 gear without one (right, Slick 4370), STD-713 cotter pins | Both magnetos on adapters with 61665 gears and MS-9245-44 cotter pins |
| Fig. 26 | 31B23592 or one of five other starters | 31B23592 |

## Read from the drawings, and conflicts

- **Magneto studs, Fig. 15 (`reconstructed`).** The list gives six 31C-12 (1-1/2 in) and two 31C-19 (2-3/8 in). The drawing points item 4 (31C-12) at the studs it draws long, at the left magneto, and item 6 (31C-19) at the short ones, at the right. The impulse magneto stands on an adapter about 12 mm thick and needs the longer stud, and the D2J's drawing shows 31C-19 at both adapter magnetos. The model puts 31C-19 at the left magneto and 31C-12 at the right. Next evidence: a photograph of the bare housing or a stud measured on an engine.
- **Nose bolts, Fig. 6 (`reconstructed`).** The drawing shows one bolt on the nose slope. Its station is the lower of the D2J's two.
- **Second STD-784, Fig. 19 item 3 (`unresolved`).** Two are listed. One closes the housing's other cooler port. The other is drawn in the opening that the STD-784 of Fig. 15 item 8 already closes, so it is listed as not placed.
- **Front plugs STD-1339, Fig. 2 item 13 (`illustrative`).** They sit on the front face. The drawing shows them inside the cylinder openings, where the model has no wall to carry them.
- **Alternator bracket (`illustrative` size).** The bent plate with two ears follows the drawing. Its length is what reaches the two pivots of the alternator the model carries.

## Listed but not modelled

- **Alternator pivots, Fig. 1 items 11 to 16, 18 to 20 and 22 to 25.** The model carries a 28 V Prestolite ALX-8403, not the 12 V LW-14371 of Fig. 25. It leaves no room for the washers, shims, strut, nuts and cotter pins.
- **Alternatives to what is fitted.** The pressure screen (Fig. 19 items 12 to 18) against the oil filter of Fig. 20, the pump cover (Fig. 17 items 5 to 9) against the pump, and the washers of a Kelly starter (Fig. 26 item 2).
- **Primer lines, Figs. 22 and 23.** The model has no primer, so it carries the four head plugs both figures list for that case.
- **Roller tappet parts, Fig. 3 item 10 and Fig. 9 items 18 and 20.**

Shown with another make or an earlier number, and marked so in the figures: the alternator, pulley and belt, the MZ-6222 starter, the LW-13216 filter canister where the E2D lists the short LW-13215, and the oil level gage LW-14798.

## Corrections this comparison found in the O-320-D2J

Reading both sets of drawings side by side showed three places that PR #406 had wrong on the D2J. They are corrected with this change:

- The 31C-19 studs belong to the magnetos and the 31C-12 studs to the governor pad; they were exchanged.
- The two STD-1623 thread inserts are in the rear face of the left case half, not on the nose slope. The exact holes are `reconstructed`.
- The upper nose bolt goes through both halves and has a nut; the front belly bolt is a tapped one. They were exchanged.

## Checks

Tested on commit `c91e8d5`, crank at 30° for the assembly audit.

- Full assembly audit: 1,191 valid solids, 63 of 63 interface rules, gates 1, 2, 3 and 5 pass.
- Overlap at rest, every listed part and the alternator bracket against each part whose box it meets (2,068 pairs, 1 mm³): the oil pump gears in mesh 26 mm³, the alternator washer in the slotted link 8.3 mm³, the drain nipple in the sump 1.1 mm³. The O-320-D2J has the same three.
- Take-apart sweep (3,882 pairs, 8 mm steps, 300 mm³): the two front main bolts cut the right case half. Their centres lie 0.1 mm left of the split line, and the teardown took the side from the centre. `core/hardware_teardown.py` now sends them out on their head's side. Every other pair is clear or an accepted contact.

## Takeaway

A side taken from a part's centre is a guess when the part spans the split line. State the side for such parts.


Two catalogues that list the same part number do not have to put it in the same place, and one item number can cover two places. Rows are therefore keyed by place (slot), the quantity is checked per place, and each engine's drawing is compared with the other's before a shared position is reused.
