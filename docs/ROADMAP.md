# Project roadmap

The owner's plan of 27 December 2026, kept here so every agent works from the same one. Dates are planning targets, not promises. The engine order was first set out in [#101](https://github.com/Gideonamani/medis/issues/101); where the two differ, this page is newer. What is actually finished is in [STATUS.md](STATUS.md).

## The idea

> Every new model should either introduce a new engineering concept, validate the reusability of our modelling architecture, or accomplish both.

Model a machine once and explain it in a hundred different ways. So we build a **family** of machines and use their differences, rather than collecting engines.

## From family to installation: four steps

The owner's process, decided on 29 and 30 December 2026. The steps say what we build; the five stages below say how. **A step ends only when a different agent from the one that did it has checked it.** Steps 2, 3 and 4 also end with the owner's look on a phone and their release.

| Step | What goes in | What comes out | Go on when |
|---|---|---|---|
| **1. Family** | The family's name and why we chose it: used in Tanzania, common, or interesting to explain | A family dossier: a living Google Doc and a dated PDF snapshot | It names every model, says why we chose the family, and lists which aircraft use each model and which of those fly in Tanzania |
| **2. Engine model** | The family dossier and the model picked; its parts catalogue, overhaul, operator's and service manuals, service bulletins, airworthiness directives, photographs, NTSB reports | A living document with first sketches; a 3D model in GitHub and the Preview Lab | The model is released, and the owner has chosen **the aircraft** and **the target level** ([L1 to L4](#how-finished-a-model-is)) |
| **3. Accessories** | What this engine on this aircraft needs, starting from [our own library](../accessories/README.md); makers' manuals and photographs | A living document and a 3D model for each accessory, usable alone and fitted to the engine | Each accessory is released, and the aircraft's type certificate allows it |
| **4. Powerplant installation** | The documents of steps 1 to 3, the aircraft's manuals, a large set of photographs, and the [groundwork checklist](installation-groundwork.md) | A living document; a 3D model in the Preview Lab with its openings, configurations and motion | The installation is released |

- **Set the target level at the start of step 2.** It says when there is enough research.
- **Choose the aircraft in step 2, from the work expected in step 4.** Fill the short [comparison of candidates](installation-groundwork.md#choosing-the-aircraft) and let the owner choose. The aircraft decides which accessories are approved, so it comes before step 3.
- **Look in the library first.** One accessory fits many engines, so step 3 can run beside step 2.
- **Give each fact one home.** The living document explains; GitHub holds the numbers the model is built from, with their sources. When a later step finds a mistake, correct the earlier document in the same piece of work.
- **The agent that finishes a model updates its living document** and, where it learned something about the family, the family dossier. An agent that cannot edit the Google Doc hands the owner the text to paste.
- **A dossier points to sources.** Its numbers go into a model only after someone has read them in the maker's own document.

Where each living document is filed is in the [Drive layout](drive-layout.md#living-documents).

### The five stages inside steps 2, 3 and 4

| Stage | What we feed it | Already here | Missing |
|---|---|---|---|
| 1. Collect | Family and accessory dossiers; engine and aircraft manuals, parts catalogues, bulletins, type certificates, accident reports; photographs of the exterior, cowling off, bare cowlings, firewall, spinner, single parts | [Research skill](../skills/engine-component-research/SKILL.md), [dossier template](component-research-dossier-template.md), [reference register](../references/README.md), [groundwork checklist](installation-groundwork.md) for installations | A checklist for a bare engine |
| 2. Break down | Parts catalogue figures and tables | Part roles, part names with numbers | The parts list read from the catalogue and compared with the model's parts |
| 3. Fit together | Mating faces, bolts, axes, hoses | `interfaces.py`, intended contacts, explode order | One list of which part joins which, and how, so a moved face shows everything that must follow |
| 4. Shape | Dimensions and photographs | [Photo to CAD](../skills/photo-to-cad/SKILL.md), [measured casting](../skills/measured-casting/SKILL.md), a [camera solver](../skills/photo-to-cad/SKILL.md#solve-the-camera-of-a-perspective-photograph) that lays the model over a photograph, evidence tag on every number | Solving several photographs together |
| 5. Check and publish | The finished model | [Cowling-off checklist](../skills/firewall-forward-review/cowling-off-checklist.md), overlap, takedown and motion checks, visual review, release records | One command that runs the stages, stops at set points and says what it needs |

**What the Archers taught.** The Archer III's exhaust was modelled wrongly because its parts catalogue arrived after the model did (stage 1). Its shape came right only when three photographs were solved together (stage 4), and that code was never kept. A leaning firewall touches the mount, both cowlings and every firewall part (stage 3).

## The thirteen powerplants

Nine at first; the owner added the turbocharged Continentals and the Baron B55 on 30 December 2026.

| # | Aircraft | Engine | What it adds | Priority | State on 27 December 2026 |
|---|---|---|---|---|---|
| 1 | Cessna 172P | O-320-D2J | The conventional tractor layout | Existing | Published; refining ([#11](https://github.com/Gideonamani/medis/issues/11)) |
| 2 | Piper PA-30 Twin Comanche | IO-320-B1A | Fuel injection, a twin, feathering | Existing | Published; refining |
| 3 | Piper Archer II | O-360-A4M | Displacement: a 172P with a bigger engine | Immediate | Under way ([#589](https://github.com/Gideonamani/medis/issues/589), pull request #594) |
| 4 | EM-11C Orka | IO-320-B1A | A pusher, and how it is cooled | Immediate | Under way ([#608](https://github.com/Gideonamani/medis/issues/608), pull request #614) |
| 5 | Robinson R22 Beta | O-320-B2C | A helicopter drive, and forced-air cooling | Immediate | Started: branch `antigravity/r22-powerplant-o320-b2c` |
| 6 | Piper PA-24-250 Comanche | O-540-A1D5 | Six cylinders and dynamic counterweights | High | 30 December: engine in the Preview Lab ([#618](https://github.com/Gideonamani/medis/issues/618)); evidence for the installation collected, 9 of 13 rows ready; 3D work starts ([#682](https://github.com/Gideonamani/medis/issues/682)) |
| 7 | Super Decathlon | AEIO-360-H1B | Oil supply when inverted | High | Not started |
| 8 | Cessna U206G Stationair | IO-520-F | Continental's way of building an engine | Strategic | 31 December: standalone engine target level set to **L2**; Step 2 groundwork (`E01–E08`, `CONT-CORE` datums, registered manuals/photos) under way ([#707](https://github.com/Gideonamani/medis/issues/707)); U206G installation remains research-only pending serial lock |
| 9 | Cessna Turbo Stationair (TU206G) | TSIO-520-M | Turbocharging, on the airframe of row 8 | Strategic | Not started; engine manuals in Drive |
| 10 | Cessna 402B | TSIO-520-E | A turbocharged working twin; the family's other crankcase | Strategic | Not started; engine manuals in Drive |
| 11 | Cessna 404 | GTSIO-520-M | A geared propeller drive | Strategic | Not started; engine manuals and the aircraft's parts catalogue in Drive |
| 12 | Beechcraft Baron B55 | IO-470-L | The 520's smaller-bore relative | Strategic | Not started |
| 13 | Beechcraft Baron G58 | IO-550-C | The 520's longer-stroke successor, on the aircraft at Tanzania's National Institute of Transport | Strategic | Not started |

Lycoming's own application table (SSP-110-3) confirms rows 4 to 7: the engine and aircraft are listed together (it says R-22, without naming the Beta). Rows 8 to 13 are Continental's. For row 10, Cessna's 1973 402B owner's manual gives the TSIO-520-E at 300 hp. Continental's TSIO-520 parts catalogue (X-30043A) and overhaul manual (X-30042A) cover both the -M and the -E. The other rows still need their aircraft's type certificate read, and row 11 a parts catalogue that covers the GTSIO-520-M: the 2007 edition in Drive covers only the C, D, F and K. Each aircraft's serial number and modification state still has to be chosen before its installation starts.

**Build order:** 172P and PA-30 refinement, Archer II, Orka, R22, O-540-A4E5, Comanche 250, Super Decathlon, IO-520-F, Stationair, TSIO-520-M, Turbo Stationair, TSIO-520-E, Cessna 402B, GTSIO-520-M, Cessna 404, IO-470-L, Baron B55, IO-550-C, Baron G58.

## Decisions

- **The Orka stays as the pusher.** It uses the LIO-320-B1A in one nacelle and the IO-320-B1A in the other.
- **The special 360 is the aerobatic AEIO-360**, not the AEO-360. It gets a demonstrator of the inverted oil system.
- **Continentals after the Super Decathlon** (30 December 2026): IO-520-F, TSIO-520-M, TSIO-520-E, GTSIO-520-M, IO-470-L, then IO-550-C. The two TSIO-520s are two engine models: the 206's -M has the sandcast crankcase with the alternator at the rear, the 402B's -E the permold one with the alternator at the front.
- **Standalone IO-520-F target level set to L2** (31 December 2026): Step 2 groundwork (`E01–E08` and `CONT-CORE` core datums) starts now in [#707](https://github.com/Gideonamani/medis/issues/707) while the Cessna U206G installation waits for its serial lock.
- **Two O-540s.** Finish the O-540-A4E5, which establishes the six-cylinder family. Then derive the O-540-A1D5 from it, and install the A1D5 in the Comanche.
- **The Comanche goes to L2, and Google Antigravity models it** (30 December 2026). A different agent checks its pull requests. It was L1 to L2 before.

## Settle first

Both affect four-cylinder models that installations are built on, so they come before more installations are frozen.

1. **[#602](https://github.com/Gideonamani/medis/issues/602):** the fours' case nose and propeller flange stood 20 and 22 mm too far back. Settled by [independent readings](../families/lycoming_parallel_valve/research/front_end_stations.md): the four-cylinder engines and both finished installations moved.
2. **[#575](https://github.com/Gideonamani/medis/issues/575):** the O-360's piston skirt overlaps the crankshaft at bottom dead centre.

## Five layers of reuse

Each layer is configured and checked on its own.

| Layer | Reuse expected |
|---|---|
| Standard hardware | Very high |
| Accessories | High |
| Engine architecture (case, cylinders, gears) | High within a family |
| Engine configuration (one dash number) | Moderate |
| Aircraft installation | Lower |

## Effort, novelty and reuse

The owner's estimates out of 5. They are not calibrated: correct them when a model is finished.

| Model | Effort | New ideas | Reuse of our parts |
|---|---|---|---|
| Archer II | 2 | 3 | 5 |
| Orka | 3 | 5 | 5 |
| R22 | 4 | 5 | 4 |
| Comanche 250 | 3 | 4 | 4 |
| Super Decathlon | 4 | 5 | 3 |
| Stationair | 5 | 5 | 2 |
| Turbo Stationair, 402B, 404, Baron B55 | Not estimated | | |
| Baron G58 | 4, if the IO-520 is finished | 4 | 3 |

The Comanche's effort was set before the A1D5 was compared with the A4E5. The [comparison](../engines/lycoming_o540_a1d5/research/01_differences_from_a4e5.md) shows another case, other cylinders and another governor drive, so 3 may be low.

## Phases

| Phase | Target dates | Work |
|---|---|---|
| 1. Consolidate | 27 to 29 December | #602, #575, a configuration matrix, the O-540-A4E5; collect R22, Super Decathlon and Continental references |
| 2. Immediate models | 30 December to 3 January | Archer II, Orka right nacelle, the R22's engine and datums, a standalone six |
| 3. Widen | 4 to 10 January | R22 installation, O-540-A1D5, start the Comanche, inverted-oil demonstrator, IO-520 research |
| 4. After classes resume | Later | Super Decathlon, IO-520-F, Stationair, Turbo Stationair, 402B, 404, Baron B55, Baron G58 |

## Four streams of work

| Stream | Work |
|---|---|
| A. Engine architecture | The O-540s and the four-cylinder corrections |
| B. Aircraft integration | Archer II |
| C. Alternative installations | Orka, then R22 |
| D. Research and verification | AEIO-360, Continental |

The owner is chief engineer and technical director. The working rules:

- One stream owns a shared family at a time. Freeze its interface sizes once they are verified.
- Installations use published interfaces; they do not change them.
- Group shared changes, then run the checks the change reaches. Keep the full run for changes that touch every model.
- Build previews separately from the engineering checks. One shared casting change (#587) cost about 474 runner-minutes.

## How finished a model is

| Level | Meaning |
|---|---|
| L1 | Engineering layout |
| L2 | Classroom ready |
| L3 | Systems ready |
| L4 | Detailed reference |

Targets: 172P L4; Twin Comanche L3; Archer II, Orka, R22, Comanche and standalone IO-520-F L2; Super Decathlon L1 with the oil demonstrator; U206G installation and rows 9 to 13 research only.

These levels say how much detail a model has. They do not replace [Principle 6](../AGENTS.md): at any level, a model is released only when it operates, explodes and goes back together, or has a written waiver. At every level, guessed shapes and unresolved evidence are marked as such.

## Comparisons the fleet makes possible

| Pair | What it shows |
|---|---|
| 172P and Twin Comanche | Carburetor against fuel injection |
| Twin Comanche and Orka | The same engine pulling and pushing |
| 172P and R22 | An aeroplane's and a helicopter's drive and cooling |
| 172P and Archer II | 320 against 360 |
| Archer II and Comanche | Four cylinders against six |
| Archer II and Super Decathlon | Normal against inverted oil supply |
| Comanche and Stationair | Lycoming against Continental |
| Stationair and Turbo Stationair | The same airframe without and with a turbocharger |
| 402B and 404 | Direct against geared propeller drive |
| Baron B55 and G58 | One airframe family, 470 against 550 |

MEDIS supplies the models and the side-by-side viewer, so the [compare switcher (#141)](https://github.com/Gideonamani/medis/issues/141) moves up. The lessons and practicals themselves belong to teaching sites such as 4212PistonEngine.

## After the Archers: automate the process

**When:** as soon as the Archer II and Archer III are listed in the Preview Lab. The owner asked on 28 December 2026 to be reminded then. **Status:** the four steps are decided (see [above](#from-family-to-installation-four-steps)); how much of them to automate is not.

**Suggested order:** the photograph tool, the catalogue comparison, the joints list, then a single command. The checklist is done. One agent working through the stages comes before several specialised agents, and the command waits until three models have gone through by hand. The Comanche 250 with the O-540-A1D5 is the first trial: close enough to reuse parts, different enough to show the gaps.

**Measure from the first run:** rounds of visual correction, times the owner had to step in, share of dimensions that are documented, and CI minutes for each release.

## Keeping this page true

Change a row in the pull request that changes its state. Record a changed decision here with its date. Put each model's tasks in its own issue.
